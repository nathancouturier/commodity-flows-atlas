# Methodology

## Summary

Two pages on how the atlas makes its figures. The numbered sections that follow hold every rule, its exceptions and the file
that applies it.

**The kinds of figure.** Every figure shows its source and its year.

| Kind | What it is | How the site shows it |
|---|---|---|
| Published | copied from its publisher | the publisher's name and the year |
| Data adapted | a sum, a share or a ratio of one publisher's own figures | the same credit, with "data adapted" |
| Atlas estimate | computed by the atlas from other figures | "Atlas estimate", two significant digits and a note that says how |
| Atlas assumption | a rule chosen by judgement: a typical port, a vessel class, a speed | "Atlas assumption" |

"To check" marks a fact that no page that opens settles.

**Trade flows** (section 1). The base is BACI, the trade file of CEPII. It reconciles what exporters and importers declare to the
United Nations, in tonnes and in dollars, for each pair of countries, up to 2024. The atlas puts its product codes into 71 cargo
groups, corrects the gross errors of unit, and estimates a missing tonnage from the declared value. Its lanes start in 2005. One
customs code can hold several goods: thermal and coking coal, or gasoline and fuel oil, cannot be told apart there. The latest
months, declared by the European Union, the United States and India, stand beside the yearly flows and are never added to them.

**Sea or land** (section 2). A customs file does not say how a cargo travelled. Rules decide for each pair of countries: by sea
when they share no border and no overland network, overland between neighbours unless the cargo is known to sail, through a foreign port for a country
without a coast. Between two mainland countries of the European Union, Eurostat's port statistics give the part by sea of each
year. Where no source tells, the site writes "sea or land not known" and draws no ship.

**Lanes and ports** (section 3). A lane is a pair of countries whose trade goes by sea. The map draws the largest pairs of each
cargo: 3,653 lanes, 85% of the 8,271 Mt that went by sea in 2024. The Route finder answers for every other pair. A lane starts and
ends at the port that a page names for that cargo in that country, or at the main port of the country when a page names one and
not the cargo. When no page names a port, the end reads "Port not known" and the line goes to a point of the coast. An export of
the United States loads at a port of the customs district that ships the most of it to that destination, and an import lands in the
district that receives the most of it from that seller.

**Routes and distances** (section 3). The line is the shortest way by sea that the class of ship can take, on Eurostat's SeaRoute
network. It is not the track of a ship. The Red Sea is drawn on the normal route, and the page says that many ships have sailed
around the Cape of Good Hope since December 2023.

**Vessels and voyages** (sections 3 and 4). Each lane has typical classes of ship, chosen from the cargo, the size of the trade, the
ports and the canals. The voyage calculator turns the figures that the reader types into days, fuel, the freight that covers a
hire and the time charter equivalent of a freight. It is arithmetic, not a market rate.

**Passages** (sections 5 and 24). The tonnes of a strait or a canal are those of the pairs whose route has to cross it. Pairs
that can choose another way are counted apart, and a trade of the United States counts by the share of each of its coasts, which its customs districts give. The number of ships comes from IMF PortWatch, which counts the ships seen on
AIS. A ship that sails with AIS off is not in it, and many do at Hormuz.

**Commodities and countries** (sections 6 and 10). Production, reserves and use are those of the agency that publishes them (USGS,
EIA, USDA, FAO and others), in its own unit. When the atlas converts a unit, the factor stands beside the figure. When two
publishers disagree, the official or primary one is shown and the difference is noted.

**Prices** (section 7). Monthly prices come from the World Bank and the IMF, daily ones from the EIA, exchange rates from the
European Central Bank. Each series keeps the unit of its publisher until the reader picks another. The atlas shows no freight
rate: for none of the sources that it has read is it established that the rates may be republished.

**Mines, plants and companies** (sections 11 and 12). They are a selection made by hand, not an inventory: an asset that is not
there may still exist. Every owner carries the year of the page that names it.

**Updates and checks** (section 13 and [`docs/UPDATING.md`](docs/UPDATING.md)). Scheduled jobs read the prices and the ship counts every
week and the annual sources every month. A source whose new file fails its checks keeps its old figures, and the others are
published. Before each publication, the checks refuse a figure that has no source or no year.

**What the atlas cannot tell.**

- Where a ship is now, what a cargo pays in freight, or what the trade will be next year.
- Which way a cargo really went. A lane is an assumption on a declared trade.
- Trade inside one country, such as coal shipped along the Chinese coast.
- What a declaration hides. A cargo can be recorded under the country where it was last loaded, or not at all. Where the figures
  show it, a note says so.

## The rules in full

How the atlas turns public statistics into flows, lanes, routes and shares. Figures that the atlas
estimates (rather than copying them from a publisher, or computing sums and ratios of one publisher's
own figures, which keep that publisher's credit and say "data adapted") are labelled **"Atlas
estimate"** in the interface and carry the source id `atlas`; the note of each says how it was computed. A rule that the atlas
sets by judgement (a typical port, a mode list, a routing threshold) is an **Atlas assumption**, and
is called one where it is shown. The figures below are those of the build from CEPII BACI V202601
(latest year 2024).

The numbers 19 to 22 are not in use: the sections keep their numbers, so that every reference to a section stays valid.

## 1. Bilateral trade flows

- **Source**: CEPII BACI, HS 1992 version (the database covers 1995–2024), which reconciles
  exporter and importer declarations from UN Comtrade. Quantities are metric tonnes, values
  thousand USD. The atlas's cache holds the years 2002 to 2024
  (`pipeline/cache/baci_flows.csv.gz`, written by `pipeline/trade/extract_baci.py`, rows below
  both 1,000 t and USD 1 million dropped; the totals of every group and year before that threshold are kept in
  `pipeline/cache/baci_group_totals.csv`, and a commodity page whose tables hold under 97% of the customs file's total in the latest year says so
  in its notes, with both figures and the part due to the threshold and the part due to the cleaning rules (in the 2024 build: natural graphite, three of
  the ferro-alloy groups, rare-earth metals, lithium, silver, unwrought tin, crude oil, coke and unwrought zinc; since the sixth release the note is written for every group that a page shows as a table,
  the groups built by hand on a page included: unwrought zinc holds 5.06 Mt of the 10.1 Mt of the file, one row, Spain to Mexico, 5.02 Mt for
  USD 61 million, being estimated at 0.021 Mt by rule 3, and coke 32.9 Mt of 34.6 Mt, 1.63 Mt being Mozambique's); lanes and their history start in 2005. The 2.4 GB database is
  not in the repository: a new version is downloaded when CEPII publishes one, normally by hand
  (see the README).
- **Commodity groups**: HS six-digit codes are grouped per commodity in
  `pipeline/trade/hs_map.py` (e.g. coal = 2701.11 + 2701.12 + 2701.19).
- **Known limits of customs data**
  - HS codes do not separate thermal from metallurgical coal; the coal lanes and the customs flows of both coal pages
    cover both. Metallurgical coal production and trade by country come from EIA, which does split them, and the
    Metallurgical coal page's Main flows come from two exporters' own statistics, not from customs data (section 10).
  - HS 1992 has a single code for all refined petroleum products (2710.00).
  - Copper concentrate tonnage is reported inconsistently (gross weight or copper content): see
    rule 8 below.
  - Origins are as declared. A cargo may be recorded under the country it was last shipped from,
    or not recorded at all; where the atlas's own figures show this, a caveat says so (below).
  - Domestic coastal trade is not covered. Customs data record trade between countries only, and
    the cleaning drops every row whose origin and destination are the same country.
- **Cleaning rules** (`pipeline/trade/clean.py`, shared by every builder so that lanes, pairs,
  rankings and flows agree). In order:
  1. **"Other Asia, not elsewhere specified".** BACI has no code for Taiwan; its code S19 is read
     as Taiwan (181.1 Mt of 2024 imports in the lane groups). The exception is crude oil from Iran
     from 2019 (`S19_UNSPECIFIED`): 3.33, 24.16, 21.65 and 26.23 Mt in 2019 to 2022 (the first three
     estimated from value) stay under BACI's own label and are shown as "Asia, not specified"
     (pseudo-place `XAS`, named in `data/countries/places.json`). They count as seaborne, are never
     routed and are not in Taiwan's imports, which then read 56.4, 49.0, 53.6 and 57.9 Mt of crude in
     2019 to 2022. This restores a label; it computes no tonnage. Mexican crude recorded under S19
     (2.78 Mt in 2018, then 13.1, 12.7, 15.2, 9.99, 8.43 and 7.88 Mt in 2019 to 2024) stays as Taiwan
     with the caveat `crude-mex-s19`, because no source read confirms its destination.
  2. **Missing tonnage** with a declared value: tonnage = value ÷ the reference unit value of the
     group and year (the median; for the bulk groups of rule 7, the tonne-weighted median).
  3. **Gross unit errors** (unit value below 1/100 or above 100× the reference, any size) are
     re-estimated the same way; for a bulk group, a row that fails against either the plain or
     the tonne-weighted median is one (coal Mozambique → Poland 2019: 201 Mt declared at 0.94 USD/t).
     Example: rare earths Turkey → Benin. A row with a tonnage and no declared value keeps its
     tonnage and is flagged `no-value` (5 rows). In the groups of `UV_KEPT_GROUPS` (sunflower seed: in 2024 the group's median
     is USD 1,289 a tonne and France's exports as a whole USD 1,021, but France → Romania, Hungary and Ukraine declare USD 10,900 to
     13,900, which the atlas reads as seed for sowing under the same code, a hypothesis since the code does not separate them, so the
     group median is no reference for such a pair) a row whose unit value is above the group reference keeps its reported tonnage
     and is flagged `uv-suspect-t`; below the reference rule 3 applies as for every group (Canada → Trinidad and Tobago 2010 at under
     USD 13 a tonne, Kazakhstan → Russia 2012 at USD 7, Tanzania → Kenya 2020 and Uganda → Kenya 2017 are errors of tonnage or value).
     The rows of `KEEP_REPORTED` keep their reported tonnage too: France → Russia sunflower seed 2024
     (292 t for USD 112 million) was an 87 kt estimate, a main flow and a lane of the headline year. `KEEP_REPORTED` is the one table
     of the rows of the new groups that rules 3 and 4 would re-estimate to more than 50 kt and five times the pair's own median of the other
     years (23 rows in all years: 19 kept as reported, the 18 of the table and France → Russia sunflower seed, and 4 re-estimated, each
     for the reason written in `test_fncb.py`, which lists the rows one by one and fails when a row that the two rules would re-estimate is
     missing from the list), each kept row with its reason beside it.
  4. **Moderate inconsistencies** (unit value below 1/3 or above 3× the reference, flows over USD 50
     million) are re-estimated only for the homogeneous goods listed in `HOMOGENEOUS` (`clean.py`): crude oil, refined products,
     LNG, LPG, wheat, corn, soybeans, soybean meal and oil, rice, sugar, palm oil, rapeseed, coffee, cocoa, cotton, urea, potash
     and DAP, and, of the groups added in the sixth release, the fertilisers and the grains that are one product each (potassium
     sulphate, monoammonium phosphate, superphosphates, ammonia, ammonium nitrate, UAN, ammonium sulphate, barley, sorghum, rapeseed
     oil, rapeseed meal and sunflower meal). Ore and concentrate groups, and every group of the metal bulks (ferrous scrap,
     chromium ore, pig iron, direct-reduced iron, coke and the ferro-alloys), keep the reported tonnage, because their grades range
     from about USD 40/t (laterite nickel ore) to over USD 2,000/t (sulphide concentrate). Among the other groups added in the sixth
     release, NPK, phosphoric acid, sulphur, ammonium nitrate with limestone, the two-nutrient compounds, sunflower seed, sunflower
     oil and pulses are not in the set either (a mix of grades, a price by the tonne of acid or of P2O5, crude and sublimed sulphur,
     seed of different uses; where the code gives a reason it is in the comments of `HOMOGENEOUS`). Two of the one-product groups that would otherwise
     qualify, coke and sunflower oil, are out for a reason of their own: the pairs that declare their own price level carry more
     than a tenth of the tonnes that rule 4 would add or remove over all years (a re-estimated row whose pair declares, in at least
     three other years, a unit value beyond the same factor 3 on the same side: the estimate would erase the pair's own level; below,
     section on the new groups). A row of `ESTIMATE_ROWS` is treated as rule 4 treats a homogeneous group, whatever its group; the
     table is empty since the sixth release (it held one row in the fifth, Mozambique → India 2016 in coke, which rule 5 now drops
     with the rest of Mozambique's coke).
  5. **Known misclassifications** are dropped (`DROP`, listed in `pipeline/commodities/QA.md`). Examples: Israeli pipeline gas to Egypt and Jordan
     declared as LNG (Israel has no liquefaction plant), and all of Mozambique's exports under the coke code, in every year and to every destination
     (since the sixth release): the EIA series of coke production (International Energy Data, series 21-1, the one that check K14 reads) gives Mozambique zero in every
     year of the file (from 1980 to 2025; its coke export series, 21-4, reads 33 kt in 2023 and 0 in the other years), so the tonnes are probably coal declared under the coke code,
     a hypothesis that no source establishes. The coke page says what was left out (1.63 Mt in the customs file of 2024, 16 years from 2005) and that these rows are not counted.
     They are out of the coke tables, lanes, passage estimates, history and totals of the commodity pages and of the commodity blocks of the country pages; the all-goods list of
     a country page is the customs value by heading of the unfiltered file, so that Mozambique's page still shows heading 2704 as declared (USD 0.257 billion in 2024), and the note says so.
  6. **Qatari LPG in 2021 and 2023** (`DROP_NEW_PAIRS`). Customs data give Qatar about 10 Mt of LPG
     exports a year from 2018 to 2024, except in 2021 and 2023, when pairs that have no LPG in either
     neighbouring year add 29.0 Mt (19 rows, reported tonnage) and 26.5 Mt (12 rows, 11 of them
     with the tonnage estimated from value). Those rows are dropped (a choice made without the owner at the
     second release) and listed in `pipeline/commodities/QA.md`: Qatar's LPG exports then read 10.1 Mt in both
     years, and world LPG 131.3 and 135.8 Mt. Several of the rows equal the LNG row of the same
     pair and year (Qatar → Italy 2021: 4.81 Mt of "LPG", 4.84 Mt of LNG), which suggests LNG cargoes
     recorded a second time under the LPG code. That cause is a hypothesis; no source states it.
     The rule is not generalised to every spike: the same test also finds Malaysia's bauxite
     exports of 2015 (25.5 Mt against 3.4 Mt in 2014 and 2016), which were real.
  7. **Unit-value anomalies of the bulk groups** (iron ore, coal, bauxite, manganese, alumina). Their
     reference unit value is the tonne-weighted median of the group and year, not the plain
     median: thousands of small, expensive parcels set the plain median (bauxite 2024: 151.7 USD/t
     against 68.9 USD/t tonne-weighted). Rows that are gross errors against the plain median are
     left out of that median, so that one bad row cannot set it (manganese India → Switzerland 2002).
     A pair-year is an isolated anomaly when its value is USD 50 million or more, the pair has data
     in the year before and after (for the latest year, the two years before), the two neighbours
     agree within a factor 2, and the pair's unit value is more than 3× or under 1/3 of both. When
     the reported tonnage is itself the odd figure (below 35% of both neighbours for a high unit
     value, or above 2.8× both for a low one) and the neighbours' unit values lie within 1/5 to 5×
     the group reference, the tonnage is re-estimated: declared value ÷ (the group reference of the
     year × the geometric mean of the pair's ratios to the reference in the two neighbouring years). The estimate therefore
     always moves towards the neighbouring years. It is an Atlas estimate (owner's decision of
     22 November 2026, flag `uv-repair`) and its note gives the tonnage customs reported. The other
     anomalies keep their tonnage and are flagged `uv-suspect` (iron ore South Africa → China 2015,
     23.8 Mt, where the value is the odd figure). On the 2002–2024 cache: 41 anomalies, 24
     re-estimated and 17 flagged. Examples: bauxite Guinea → China 2023, 13.8 Mt declared for
     USD 6.39 bn (464 USD/t, against 64 and 68.9 USD/t in 2022 and 2024), estimated at 100.6 Mt, so
     that world bauxite trade in 2023 reads 162.1 Mt instead of 75.3 Mt; coal Mozambique → Japan 2019,
     101.35 Mt declared at about 2 USD/t, estimated at 1.52 Mt; coal Indonesia → Taiwan 2014, 5.03 Mt
     declared, estimated at 23.4 Mt.
  8. **Peer unit value** (`PEER_UV`): Chilean copper concentrate. A Chilean row whose unit value is
     more than 1.8× that of Peruvian copper concentrate to the same destination and year (Peru's
     unit value to that destination when it shipped at least 50 kt there at a unit value within a
     factor 2 of its yearly average, otherwise Peru's average of the year) is re-estimated at that
     unit value of Peru times Chile's usual ratio to Peru: the median, over the years in which
     Chile's declarations are in line, of Chile's unit value of the year over Peru's. A year is in
     line when Chile's rows above the 1.8× threshold hold under 20% of its declared value
     (`PEER_CLEAN`); the ratio is computed from the data at each build (1.125 on the 2002–2024
     cache, from 2002, 2009, 2014 to 2020 and 2023), because in those years Chile's concentrate
     reads above Peru's (0.93 to 1.17 times in 2015–2020 and 2023), so Peru's unit value alone would
     overstate Chile's tonnage. Chile reads 7,000 to 8,000 USD/t in some years against about 2,000
     for Peru, as if its tonnage were contained copper; a tonnage declared in contained metal is the
     plausible cause, not established. The rule changes 221 rows from 2002 to 2024; in 2024, 11 rows
     declared at 4.81 Mt become 12.3 Mt, and Chile's exports read 12.4 Mt (Chile → China 2.79 Mt
     declared, 8.24 Mt estimated), against 12.85 Mt in 2019, 12.40 Mt in 2020 and 10.27 Mt in 2023,
     years in which Chile's declarations are in line and nothing is estimated for its large flows;
     2021 reads 11.4 Mt and 2022 10.0 Mt. Checked against
     Cochilco's export tables of fine copper in concentrate (free tables, available to 2021 only),
     the estimated tonnage implies a steady grade of 29 to 32% copper in 2010–2013 and 29% in 2021,
     next to 27 to 30% in 2014–2020, where the declared tonnage implies 44 to 56% in 2010–2013 and
     70% in 2021, impossible for a concentrate (Cochilco's figures are not published by the atlas).
  9. **Ore price in the lithium chemicals group** (`DROP_LOW_UV`, threshold `LITHIUM_MIN_UV`: 1,500 USD per tonne). Lithium
     carbonate and hydroxide (HS 283691, 282520) trade at thousands of USD per tonne. A row of the group
     whose reported unit value is under that threshold is dropped, in every year, unless its tonnage was
     estimated from value by the rules above. The flows are priced like ore or concentrate (in 2024:
     Nigeria → China, 8.60 kt at 286 USD/t; Brazil → China, 6.48 kt at 1,110 USD/t); that they hold a
     product or a weight declared under the wrong code is a hypothesis, no source states it. The rule
     works on the frame after the other rules, with their reference unit values, so that no other row
     changes. It sits here, and not in the commodity builder as before, so that the lanes, the pairs,
     the commodity page, the chokepoint estimates and the country profiles read one frame: the page
     and the lane file give the same world exports. The rows are listed in
     `pipeline/commodities/QA.md` with the rows of rule 6, and the lithium page and the lane file's year
     notes say which flows are left out and why. On the 2002–2024 cache the rule drops 33 rows in 15 years;
     in 2024 the two flows above, 15.1 kt of the 504.3 kt of the group.
  10. **A tonnage far above the volume: LPG from the United States to Mexico** (`us_lpg.CORRECTED`, flag `est-volume`). CEPII BACI gives
     9.33 Mt for this pair in 2024 at 252 USD/t, 0.39 times the group's median unit value. The US Census Bureau's export detail file
     (EXDB, December 2024) gives, for exports to Mexico in 2024, 9.38 million m3 under code 2711120010 (propane of 90% purity or more: 9.36 million m3 of
     domestic exports and 0.01 million m3 of foreign exports), 0.88 million m3 under 2711120020 (other propane: 0.46 million m3 of domestic and 0.42 million m3 of
     foreign exports) and 0.17 million m3 of butanes under 2711130000 (domestic exports; the file has no foreign export of this code to Mexico): 10.26 million m3 of
     propane and 10.43 million m3 of propane and butanes, each with the foreign exports (the quantities of `pipeline/cache/us_lpg_volumes.json`, which sum the domestic and
     the foreign exports of a code; the split into the two is read from the file in `raw/`). The customs tonnage is 0.76 (2021), 0.76 (2022), 0.98 (2023)
     and 0.90 (2024) times the volume in cubic metres of the United States' own statistics (EIA's exports by destination for the first three
     years, 9.75, 10.33 and 9.98 million m3 of propane and butanes; the Census quantity of 10.43 million m3 for 2024), and 1.51, 1.48, 1.92 and
     1.77 times the tonnage that this volume gives at the density of the cargo. A volume in cubic metres read as tonnes, for part or all of the
     declarations, is a plausible cause: it is not established here. EIA's exports by destination (propane, normal butane, isobutane, in thousand barrels a day, from the Census Bureau's
     customs data) run from 2004: from 2004 to 2020 the customs tonnage of the pair is 0.7 to 1.2 times the tonnage of EIA's volumes at the density
     of the cargo, and its unit value 0.5 to 1.4 times the group's; in 2021 to 2024 it is 1.5 to 1.9 times and 0.39 to 0.56 times. The tonnage of
     2021, 2022, 2023 and 2024 is therefore replaced by the volume of the United States' own statistics times the density of the cargo (an Atlas
     estimate, source id `atlas`, the note of the row gives both figures): EIA's volumes for 2021 to 2023, the Census file's own quantity for
     2024, at the densities of the Census file (the shipping weight of the cargo that went wholly by vessel over its quantity: 505.5 kg/m3 for
     propane, 582 for the butanes). The pair reads 4.94, 5.31, 5.06 and 5.28 Mt in 2021 to 2024 (customs 7.44, 7.87, 9.74 and 9.33 Mt), and world LPG
     trade 128.8, 138.8, 131.1 and 140.8 Mt (customs 131.3, 141.3, 135.8 and 144.8 Mt in the released file). The years 2004 to 2020 are as
     reported; 2002 and 2003 cannot be checked (EIA's series start in 2004). The same check was made for the United States to Canada: from 2015 the
     customs tonnage is 1.1 to 2.0 times the tonnage of EIA's volumes, against 0.5 to 1.2 before, and the unit value falls under two thirds of the
     group's, but EIA's figures for Canada are whole numbers of thousand barrels a day that are small, and three of the ten years stay inside the
     earlier range: no year is replaced, and the LPG page says so. The Census file also gives the three Asian buyers a vessel tonnage
     (Japan 14.6 Mt, China 10.3 Mt, South Korea 5.30 Mt) that differs from CEPII BACI's pairs (6.17, 18.0 and 7.18 Mt) while the sums agree within
     4%: those pairs are not changed, and the page says so. The estimate is made after the other rules, with their reference unit values,
     before rule 9; the cache is `pipeline/cache/us_lpg_volumes.json` (what `pipeline/trade/us_lpg.py` reads from raw/census and raw/eia). The Census file
     (a 78 MB zip) and the EIA pages are downloaded by hand and no scheduled job fetches them: the data are for the calendar year 2024 and the EIA
     release of 30 October 2026, and a later year is read by putting the new file in raw/ and running the script again.
  11. **Flows that the importer declares and CEPII BACI records at under 2 kt a year in 2017 to 2024 (the atlas's extract has no row for the pair in 2021, 2022 and 2024): tin ores and concentrates from Myanmar to China**
     (`comtrade_tin.ADDED_FLOWS`, flag `added`). China declares 76 to 293 kt of tin ores and concentrates (HS 260900) from Myanmar in each of
     2017 to 2024 (UN Comtrade, public preview, China as reporter, imports; net weight), the first origin every year and 48% to 99% of its
     imports; CEPII BACI, in the extract the atlas reads (flows under 1,000 t and USD 1 million are dropped), has at most 1.6 kt a year of this pair in those
     years (161 t in 2023, no row in 2021, 2022 and 2024).
     The cause of the gap is not established. The atlas takes the flow from China's declaration, year by year, pair by pair: a year in which the
     customs file holds under a tenth of the declared tonnage has its row added or replaced (2023: 161 t replaced by 180.5 kt), the value being
     the CIF value that China declares, and each row says in its note that it comes from China's import declaration, UN Comtrade, and not from CEPII
     BACI. The row is flagged in the pairs file (bit 4 of `f`, the source id in `added`), the Route finder, the country pages of Myanmar and China and the year
     notes of the lane file say where it comes from, and the checks of `pipeline/trade/checks.py` read the customs file as BACI has it (the added rows left
     out and the rows they replaced put back), so that no note compares a figure of UN Comtrade with BACI's neighbouring years as if it were BACI's.
     It is a declared figure, not an estimate (`imputed` false, no "Atlas estimate" mark). Only this pair is listed; every other cell where
     the two sources differ (Brazil in 2023 and 2024, DR Congo's value in 2022, Bolivia) is left as BACI has it. The years before 2017 keep
     BACI's figures: the answer of 2016 carries no net weight, and the years before were not loaded, so the series of the pair breaks between 2016
     and 2017. Myanmar to China moves overland (the countries share a border and neither is landlocked): no sea lane and no passage. Myanmar's
     own export declaration was not loaded. The cache `pipeline/cache/comtrade_tin_china.json` holds, for each year, China's declared total, the
     Myanmar figure and the five largest origins, with the flag of an estimated net weight; the answers stay in raw/, under UN Comtrade's terms. The calls
     (one per year, two minutes apart, no key) are made by hand; no scheduled job makes them, and a year is added by fetching it and running
     `pipeline/trade/comtrade_tin.py` again.
- **Tonnage estimated from value is an Atlas estimate.** Every row whose tonnage rules 2, 3, 4, 7, 8 or
  10 re-estimate carries a note that starts with "Atlas estimate" and gives the method, the declared
  value and the tonnage customs reported. Where such a figure is shown on its own (a lane's flow, a
  row of a flow table) it has the source id `atlas` and `est: true`, the site prints "Atlas
  estimate" beside it and rounds it to two significant digits at display (the data keep full
  precision, so that lane files, pairs files and totals still add up); no share of the
  destination's imports is written for it. Past years estimated from value are marked on the lane
  chart. Totals that include estimated rows keep the source of the data (`baci`) and say how much
  is estimated: a lane file's year note when it is 0.5% or more of the year's seaborne tonnes (the
  file's `estY` gives that share for every year), a
  ranked table's note when it is 1% or more of world tonnage (from 10%, "includes an Atlas
  estimate", and the world total keeps three significant digits); a country row of which half or
  more is estimated is itself labelled "Atlas estimate" (with the source id `atlas`). In 2024, 194
  rows and 78.1 Mt of the lane groups (0.94% of their 8,271 Mt) are estimated (the sea and transit pairs of the pairs files with the flag "estimated from value"); the largest are crude
  oil United Arab Emirates → Thailand (24.5 Mt), wheat Russia → Egypt (11.1 Mt) and copper
  concentrate Chile → China (8.24 Mt). The share of each lane group's 2024 seaborne tonnes that is
  estimated is the field `est` of its lane file: 33.0% for copper concentrate, 12.3% for potassium sulphate, 8.1% for wheat, 4.2% for LPG (1.3% in the
  released file: the part by sea of the United States → Mexico pair, an estimate from a volume, is now in the seaborne tonnes), 2.0% for
  sulphur, 1.8% for crude oil, 1.2% for direct-reduced iron, under 1% for every other group.
- **History rule** (`clean.history_flags`). A year of a pair's 2005–2024 series is blanked only on
  evidence: when rule 7 flagged it, or when it is a sharp one-year change (below 35% or above 2.8×
  both neighbouring years, by more than 2 Mt) whose unit value is off by more than 2.5 times against
  the neighbours. Its chart then says "suspect". A sharp change whose declared value moved with the
  tonnage is kept as reported ("kept"), and a year with no record at all stays empty with "no
  customs record" ("nodata"). Sustained changes (two years or more) are never touched: China's
  2021–22 ban on Australian coal, for example, spans two years. A year that a check finds in
  conflict with another source (check K2), or whose tonnage is probably counted twice or too high (check K15), carries its note ("check").
- **Checks** (`pipeline/trade/checks.py`) compare the cleaned customs data with the other sources
  on disk. They never change a figure and never stop a build: their findings go to
  `pipeline/cache/trade_checks.json`, to `pipeline/commodities/QA.md`, and, where stated below, to
  a note beside the figure. A check whose file is missing (as on the runner of the scheduled jobs)
  does not run, and its previous findings are kept.

  | Check | Against | Finding |
  |---|---|---|
  | K1 | USDA PSD exports and imports, marketing years Y-1 and Y (EU27 as one trader) | a top-12 trader of a crop below 75% of the smaller PSD figure, or above 125% of the larger by 0.5 Mt or more |
  | K2 | USDA PSD imports of the importer, the same two marketing years | a pair of 1 Mt or more above 125% of the larger PSD figure, by 0.5 Mt or more (note on the lane year) |
  | K3 | EIA crude production (series 57-1, thousand barrels a day), converted at 7.33 barrels per tonne, the atlas's median, over 1980 to 1999, of the ratio of two EIA series for United States crude oil production, in barrels and in tonnes | exports above 105% of production; 95% to 105% listed |
  | K4 | EIA coal exports and imports (series 7-4, 7-3) | a top-15 trader differing by more than 25% |
  | K5 | EIA gas trade | not run: EIA gives gas in volume and energy units, customs in tonnes, and no file on disk gives a conversion for each trader's gas |
  | K6 | BACI itself | an exporter with 2% or more of the group in both neighbouring years and under 25% of their mean (a gap), or above 2.5× both and 3 Mt more (a spike) |
  | K7 | BACI itself | an importer above 1.5× both neighbouring years, 3 Mt more, and 2% or more of the group |
  | K8 | BACI itself | a pair of the latest year that was 2 Mt or more the year before and lost more than half, or that more than doubled by 2 Mt or more (worded as a change against the year before) |
  | K9 | IMF PortWatch | the passages, section 5 |
  | K10 | USGS Mineral Commodity Summaries | exports above 105% of mine or plant production (potash converted to K2O at 0.632, urea to nitrogen at 0.4665, both from molar masses), or an exporter of 0.5 Mt or more that USGS does not list as a producer |
  | K11 | the atlas's own infrastructure layers | an LNG exporter with no export terminal in the layer, a crude importer of 1 Mt or more with no refinery in it (QA file only: the layers are hand-built and incomplete) |
  | K12 | the gateways | a pair of 0.5 Mt or more whose main route is more than 2.5× the great-circle distance of its ports (QA file only: it points at a wrong gateway) |
  | K13 | the usual unit value of the product (tonne-weighted median of the group-year) | a pair of one product (unwrought metals, alumina, coke, pig iron, direct-reduced iron...) declared under half of it, 10 kt or more and 1% of the group; the caveat names the cheaper product that may be declared under the code: scrap or alloy by default, coal for coke, iron ore or scrap for pig iron and direct-reduced iron |
  | K14 | EIA production of the product (coke: series 21-1, with the metallurgical coal series 130-1, production, and 130-4, exports, of the Metallurgical coal page, not all coal, series 7-4; the coke export series 21-4 is read for the note on what a page leaves out) | an exporter of 1% or more of the group's recorded exports that has a series in the EIA file and no production in its latest year (it finds Zimbabwe, 0.893 Mt, of coke in 2024; Mozambique's coke, 1.63 Mt, is dropped by rule 5 of section 1 and is no longer a finding); a country with no series is not reported. The note on the row, the page and the lanes says what the customs data record and what the EIA series reads, and that the tonnes may be another product declared under the code (metallurgical coal where the page's EIA tables show the country as a producer or exporter of it). Where the series has production in an earlier year the note quotes its last two years with production (Zimbabwe: 399 kt in 2022 and 5 kt in 2023) and gives two readings the same weight, that the series no longer covers the country's plants (a series that falls to nothing may be a series that stopped) or that part of the tonnes is another product declared under the code; neither is established here. Where the series reads 0 in every year, the second reading only |
  | K15 | UN Comtrade: what the importers and the exporters of a cargo each declare for the year, and by customs procedure where a country gives it (a reading by hand, kept as sums in `pipeline/cache/comtrade_mirror.json`) | an importer or an exporter that declares one cargo about twice: its tonnage in the customs file is at least 1.5 times that of the year before and 100 kt above it, and on the pairs that both sides declare it declares 1.6 to 2.6 times what its partners do, those pairs holding at least a third of its declared total; or two customs procedures of its declaration hold the same tonnes (50 kt or more), within 5%, and it declares at least 1.6 times what its partners do. "flag" where two procedures hold the same tonnes, "watch" where the two declarations are only far apart, which proves no double count. In 2024: 19 cargoes, 9 of them "flag", all of Morocco. A finding is in the QA file only, except for the cargoes that were read partner by partner (`REVIEWED` of `comtrade_mirror.py`: eight of these nine, two imported and six exported), which have a warning (below) |
  | K16 | the same reading of UN Comtrade: what the seller and the buyer of a pair each declare, with the customs codes of each side | a pair that both sides declare in tonnes and that the customs file holds well above both declarations (1.3 times the larger one and 100 kt more), or as their sum (within 2%, the smaller being at least a fifth of the larger), 1 kt or more above the larger one. "flag" where the figure is the sum, or where the two sides use different codes of one cargo group (what both declare under the same codes is at most half of the smaller declaration); "watch" where both use the same code. In 2024: 131 pairs, 128 of them "flag" (below) |

- **No "provisional" label on the latest year.** Neither CEPII's BACI page nor the readme of the
  release says that the latest year is provisional or will be revised, and the pairs that halve
  from one year to the next are no more frequent in 2024 than before: 62 of the 679 pairs of 2 Mt
  or more in 2023, against 53 to 88 of 655 to 693 in each year from 2019 to 2023. What is
  established is narrower: some pairs of the latest year are incomplete. Check K8 marks them (bit 3
  of the pairs table, a note on the flow) and checks K1 and K2 put the USDA figure beside them (corn
  United States → Mexico: 7.77 Mt in customs data for 2024 against 24.2 and 25.9 Mt of Mexican
  corn imports in USDA PSD for 2023/24 and 2024/25). Nothing is replaced.
- **Caveats** (`pipeline/trade/caveats.py`, written to `data/freight/caveats.json`) are the
  warnings attached to an origin, a pair or a group whose customs figures are known to be
  incomplete or doubtful: unrecorded exports (Iran, Venezuela, Russian crude to Turkey, Iranian
  LPG), exports above production (Malaysian and Emirati crude, Omani urea), breaks in a series
  (Iranian urea, Belarusian, Uzbek and Turkmen potash), flows that rest on importers' declarations
  (Russian grain and refined products, with the USDA export figures beside), unchecked origins
  (LPG from Oman and the United Arab Emirates to China), the Mexican S19 destination, re-export
  hubs (refined products of the Netherlands, Belgium and Singapore; Dutch crude), the cargoes that a country probably declares twice (kind `counted-twice`:
  eight of Morocco in 2024, described below), and the declared destination or origin that is a landlocked trading centre
  (kind `landlocked-centre`: Qatar → Switzerland sulphur, 1.13 Mt, 23.5% of Qatar's exports and 98.8% of Switzerland's imports; Zambia → Switzerland refined
  copper; Malaysia → Switzerland and Switzerland → Malaysia iron ore; the cargo probably ends, or started, elsewhere, a possible reading; the tonnes stay in the
  tables and are counted at the passages of the route to the declared country, and no generated route is built from the pair). 43 are active for
  2024. They are shown on the lane, the flow rows, the commodity tables, the country profiles, the
  Route finder and the notes of the chokepoint shares. Rules of writing: every number in a caveat
  is filled by the builder from the data (none is typed in the registry); a cause is worded as a
  hypothesis ("a plausible cause; it is not established here") unless a cited source states it; an
  entry tied to a check is shown only while the check fires; an external figure keeps its own
  source and year and is never mixed into a table.
- **Causes stated by a source, and figures given beside a gap (crude oil).** The rule above has one exception, and it has conditions. A cause is a
  hypothesis unless a cited source states it; where a source does, the sentence is that source's, in quotation marks and in its words, with the source and its date, and it
  says whose data the statement is about. Two statements of the U.S. Energy Information Administration are used, and the sentences and figures of both are
  kept with their address, date and reading day in `pipeline/cache/eia_crude_statements.json`, which `caveats.py` reads (a figure is typed nowhere else);
  `pipeline/tests/fixtures/eia_crude_quotations.json` holds the sentences as the pages print them and a test compares the two.
  *Malaysia*: the article of 11 February 2025 on China's imports says that the large difference between China's imports from Malaysia and Malaysia's production
  stems from cargoes initially shipped from Iran and then relabeled or transferred to avoid sanctions. The figures of that sentence are China's customs data
  and Bloomberg's, as the article's data source line gives them, not the atlas's CEPII BACI figures; the Malaysia caveat prints the atlas's own figures first
  and EIA's sentence after them, and no sentence says that the tonnes of the atlas's table are Iranian. The Emirates caveat has no such statement and keeps
  its hypothesis, word for word. *Iran*: the country analysis brief of 10 October 2024 gives EIA's estimates of Iran's exports, of their share going to China
  (on tanker tracking data) and, from Vortexa data, of its oil exports in the first eight months of 2024; they are aggregates, no vessel position, and the year of
  each is the brief's, not the customs year of the table. The caveat cites them in one sentence, after the customs figures, as a single cited estimate: they are
  not a table, are never in a flow, a lane, a total or a rank, and no file of them is offered (registry entry `eia-cab`). *Panama*: the importers table of the
  crude oil page carries a note on the row of an importer whose customs tonnage, converted to barrels a day with the page's own barrels per tonne and the days of
  the table's year, is above `IMPORT_DEMAND_RATIO` times its total oil demand (EIA petroleum and other liquids consumption, all liquids, not crude alone) and
  above `IMPORT_DEMAND_MIN_MT` million tonnes. Both limits are assumptions of the Atlas, 3 times and 10 Mt, not published thresholds; every figure of the
  note is computed from the tables of the page; the cause is a hypothesis (crude that passes through the country or is stored there and is declared as imports), and the
  Trans-Panama pipeline is named only while the engine's gateway rows of Panama say that it carries crude. The note is not a registry entry: it tags no lane,
  has no text in the Route finder and no check, and no flow, lane, total or rank changes. The customs year of the tonnage and the year of the demand differ
  and are both printed. The United States note is described in section 10 ("United States crude, by customs district").
- **A cargo counted twice (check K15): eight cargoes of Morocco in 2024.** CEPII BACI makes one figure from the two declarations of a flow. A tonnage that one side counts twice therefore
  enters the atlas, whole or in part, and nothing in the file shows it. UN Comtrade has the two declarations side by side.
  - *What was read.* The annual declarations of 2024, on 30 December 2026, by hand (`pipeline/trade/fetch_comtrade_mirror.py`; "Source: UN Comtrade."). For each of the 365 cargoes of a
    country, 213 imported and 152 exported, that rise in the customs file by half or more and by 100 kt or more between 2023 and 2024, and for those of which two customs procedures of a
    country hold the same tonnes: what the country declares, what its partners declare on the same pairs, and the country's customs procedures where it gives them (35 of the 150 countries of
    the reading do). Both sides are read under the same codes, listed in `CODES` of `pipeline/trade/comtrade_mirror.py` (net weight). Two of the 71 cargo groups are not read, spodumene and
    rare earths, for the reasons that the same file gives. For the eight cargoes of the table below (`REVIEWED`) the reading also has each partner, the value, what a partner declares under a
    heading with no finer code, and the other pairs of these partners that the customs file holds well above both declarations; and it has Morocco's total of all goods, by procedure.
  - *What was found.* Morocco's data of 2024 are its first with a breakdown by customs procedure. Its total is the sum of two procedures: for imports, the goods cleared for home use and
    those in inward processing (goods to be processed and exported again); for exports, those exported outright and those exported after inward processing (made from imported goods). For
    these eight cargoes both hold nearly the same tonnes, partner by partner. The partners that declare their side of the flow declare about half of what Morocco does. For two of the cargoes
    they say less: the pairs that both sides declare hold a quarter of Morocco's total of two-nutrient fertilisers and 37% of its sugar, and the buyers declare there 38% and 25% of what
    Morocco does.

    | Thousand tonnes, 2024 (source: UN Comtrade) | Morocco's total | Home use, or outright | Inward processing | Pairs that both sides declare | Partners, on these pairs | Morocco, on these pairs |
    |---|---|---|---|---|---|---|
    | Imports of sulphur (HS 2503 and 2802) | 16,573.8 | 8,290.0 | 8,283.8 | 9 | 4,799.5 | 10,777.1 |
    | Imports of ammonia (HS 281410) | 3,697.3 | 1,848.7 | 1,848.6 | 7 | 1,500.5 | 3,093.7 |
    | Exports of DAP (HS 310530) | 7,830.6 | 3,937.3 | 3,893.3 | 46 | 3,229.5 | 5,875.5 |
    | Exports of MAP (HS 310540) | 7,523.7 | 3,763.9 | 3,759.9 | 37 | 3,431.7 | 7,022.3 |
    | Exports of superphosphates (HS 3103) | 5,139.1 | 2,602.6 | 2,536.5 | 34 | 2,156.0 | 4,102.6 |
    | Exports of phosphoric acid (HS 2809) | 4,361.5 | 2,208.8 | 2,152.7 | 26 | 2,317.1 | 4,311.7 |
    | Exports of two-nutrient compound fertilisers (HS 310551, 310559, 310560) | 2,246.4 | 1,123.2 | 1,123.1 | 11 | 216.8 | 564.6 |
    | Exports of sugar (HS 1701) | 1,313.9 | 657.1 | 656.8 | 31 | 121.8 | 492.4 |

  - *What Morocco publishes.* Two Moroccan publications count the goods of 2024 once. The annual report 2025 of the Office des Changes, the exchange office, gives 9,108 million dirhams of
    raw sulphur, 9,102 of them in inward processing (8.29 Mt at the report's average price, an Atlas calculation), 8,815 million dirhams of ammonia, 8,812 of them in inward processing, 2.21
    Mt of phosphoric acid, 0.657 Mt of sugar and 12.4 Mt of fertilisers of every kind, where the four fertilisers of the table make 11.4 Mt counted once; 98 to 100% of the value of these
    exports leaves after inward processing. The reference document of OCP S.A., the phosphate company, gives about 7.89 Mt of sulphur imported, 1.8 Mt of ammonia used and, sales in Morocco
    and by its trading companies included, 4.16 Mt of DAP, 3.77 of MAP, 2.69 of triple superphosphate and 1.16 of NPS sold. No page read says that the total of UN Comtrade counts the goods
    twice: this is the atlas's reading, and the pages say "probably". The figures of the two publications are in `pipeline/cache/morocco_statements.json`, each with its page, its table and
    its cell, or its sentence for the sulphur of OCP S.A.; none is typed in a text.
  - *What the pages say.* No figure is replaced. On the page of a cargo the whole warning stands under the table where Morocco is, the importers or the exporters (sugar apart, whose
    tables are USDA's: its page has one short sentence, with the total of the lanes). Its first sentence says for how many of Morocco's partners the figures are too high, where that is not all of them: "for 9 of its 12 sellers here". "Here" is the atlas's customs file, which leaves out a pair under
    1,000 tonnes and 1 million US dollars; the pairs that both sides declare are counted at UN Comtrade and can be more. The table on the other side has its own warning: by how much the
    figures of the partners with the largest excess are above Morocco's single count. A page with several of these cargoes says once what is the same for all. One short sentence stands with the other
    figures that hold the second count: the total of the lanes (which speaks for the key figures too), the largest changes, the concentration, the footnote of the table of the latest
    months, and the notes at the end of a page that give such a total. The lane, the row of a flow and the Route finder have a sentence on the pair, with the two declarations and the day of the reading; the page of the lane folds the whole warning
    under it. The partner's line on its country page has the sentence in fewer words, before the other notes of the line, with the value where that is too high as well, or the value
    alone for sugar, whose tonnage there is USDA's; it is about the latest year, and a line shown for a year chosen in History goes without it. The year 2024 of the lane's chart is marked. The note
    of a cargo's share at a passage, or of a corridor share, says whose cargo is probably counted twice in its tonnages and gives the share with that cargo counted once in both of them, the part and
    the seaborne total: a calculation of the atlas from CEPII BACI and UN Comtrade (`share_once` of `build_freight.py`, `once` of the estimates of `data/freight/chokepoints.json`). It says so where
    the part holds 0.05 Mt or more of a second count, and, where the total alone holds one, where the share would change by half a point or more. The line of an alert banner gives the share counted
    once where it differs from the other once both are rounded, and one line above the two lists of countries of a passage says that some of their sums hold such a cargo. The CSV files of the lanes and of a passage have a column `note`, the first for the whole note of a lane, the second for the
    sentence on such a pair, both without the clauses that quote UN Comtrade. The page of Morocco has one warning for the eight, above its lists: it names them, and folded under it are the
    declarations of both sides, in a table that holds UN Comtrade's figures alone, and what the two publications give. Each of their lines there gives, counted once, the tonnage and
    the value that are too high in it (for sugar the value alone, its tonnage being USDA's; for superphosphates the tonnage alone), and the lists of customers and suppliers say in a few words what the figure of a pair probably is. One line above its two lists of all goods says that their totals are probably too high,
    and gives them counted once.
  - *What stays in the figures.* The second count is still in the tables, the shares, the ranks and the world totals of 2024. In the customs file, less Morocco's single count: 4.51 Mt of
    sulphur (12.798 less 8.290), 1.72 of ammonia (3.565 less 1.849), 2.31 of DAP (6.250 less 3.937), 1.13 of MAP (4.891 less 3.764), 0.94 of superphosphates (3.545 less 2.603), 0.90 of
    phosphoric acid (3.108 less 2.209), 0.90 of two-nutrient fertilisers (2.025 less 1.123) and 0.48 of sugar (1.134 less 0.657). Over the doubled pairs alone the excess of sulphur is
    larger, 4.92 Mt, because the figure that the customs file keeps for Kazakhstan is below the one that Morocco declares. The value holds it too, superphosphates apart (1.36 billion
    dollars, 1.34 counted once). With the single count in its place, and the figures of the others as they are, Morocco would be second and not first for the imports of sulphur and the
    exports of DAP (after China), third and not first for the imports of ammonia (after India and the United States), fourth and not second for the exports of two-nutrient fertilisers, 13th
    and not 8th for those of sugar in the customs file, and still first for MAP, superphosphates and phosphoric acid (`rank` in the entries of `data/freight/caveats.json`). Its page says
    that some of the ranks are too high and prints no other one: it would set one source against another. Its two lists of all goods hold a part of the second count of what is in inward
    processing: UN Comtrade's total of 97.95 billion dollars of imports is 76.57 cleared for home use and 21.38 in inward processing, that of 80.57 billion of exports 45.90 outright and
    34.67 after inward processing (read on 30 December 2026), and the lists have 95.1 and 59.9 (CEPII BACI).
  - *Which pairs are said to be doubled.* The customs file does not hold every pair twice: its one figure for a flow can be either declaration, or lie between the two. The tonnage and the
    value of a pair are judged each by itself, with the same limits. A figure is said to be "counted twice" when it is at least 1.5 times (`TWICE` in `caveats.py`) the larger of its two
    single counts, Morocco's and the partner's; "counted more than once" when it is also above 1.1 times (`MORE`) what Morocco declares with the second count; and "too high" from 1.1 times
    the larger single count on (`RAISED`). A tonnage within 5% (`OWN`) of the partner's own declaration is said to match it, and nothing is said of the others. In tonnes, 82 pairs are
    counted twice, one more than once, 47 are too high and 21 match. In value, 42 are too high or counted twice or more, by 10 million dollars at least (`NAMED_EXCESS`). The whole cargo is
    said to be counted twice "in part" when the file holds less than 1.5 times Morocco's single count: MAP, superphosphates and phosphoric acid. Brazil's superphosphates are an example of a
    match: 1.09 Mt, as Brazil declares, where Morocco declares 2.18. Two sellers of sulphur match too, in tonnes. For Kazakhstan the customs file keeps the seller's 3.61 Mt, where Morocco
    declares 8.11, but a value of 0.88 billion dollars, twice the 0.44 that Morocco declares once. The United States declares about as much as Morocco's two procedures together (0.074 and
    0.075 Mt), so the text on that pair does not call them one cargo. Saudi Arabia's sulphur, 2.62 Mt, is above even the 1.83 Mt of Morocco's total and is said to be counted "more than
    once": Saudi Arabia declares 0.826 Mt of it as HS 2802 and Morocco declares it as HS 2503, both codes are in the atlas's group, and CEPII BACI works code by code, so the same cargo
    probably stands under each of them. That is a reading of the figures, not established by a source.
  - *What is not shown.* The other ten findings of the check, all "watch", are in `pipeline/commodities/QA.md` and on no page. Two of them are Morocco's, and the two procedures of each are
    further apart than the 5% of the check: its exports of NPK (HS 310520, 1.14 Mt in the customs file) hold 774.7 kt outright and 714.7 kt after inward processing, and its imports of potash
    (HS 310420, 0.58 Mt) 346.9 kt cleared for home use and 273.5 kt in inward processing. A part of these tonnes may be counted twice as well; the figures do not say how much. A ninth
    cargo of Morocco is a "flag" and has no warning: its exports of steel (0.12 Mt in the customs file) hold 64.1 kt outright and 63.4 kt after inward processing. Its buyers were not read one by one.
  - *When the year changes.* The reading is of one year. When a newer CEPII BACI makes another year the latest, the warnings of the tables and of the flows and the one of Morocco's page
    stop, the marks of 2024 stay under the charts and in the note of the lanes' total of that year, and the build prints that the new year has no reading. The end of the second count then shows as a
    fall, and two texts say so: the largest changes of a page (`twice` of a series of `data/commodities/history`, the years whose table holds a second count) and the note of check K8 on a pair. A
    table of 2024 chosen in History then has no warning. If Morocco corrects its data and a later CEPII BACI holds the correction, the warning of a cargo goes by itself once the customs file holds less than a fifth
    (`HELD`) of its second count. [`docs/UPDATING.md`](docs/UPDATING.md) says how to make a new reading.
- **One cargo under two customs codes (check K16).** CEPII BACI makes its one figure from the two declarations of a flow code by code, with the six digits of the 1992 edition. Where the seller and the
  buyer declare one cargo under two codes, it finds one declaration under each and keeps both; where the two codes are in one cargo group of the atlas, the group holds both. Coal from the Philippines to
  China in 2024, 15.89 Mt here, is 8.17 Mt that the Philippines declares as HS 270119 and 7.72 Mt that China declares as lignite, HS 2702.
  - *What was read.* The declarations of 2024 of the reading above, pair by pair, for the cargoes of `CODES`: 23,770 pairs are declared by both sides in tonnes. Coal, wheat and phosphate rock, which that
    reading takes by heading, were read by six-digit code as well (`codes_<year>` of the reading program), to know which codes each side uses.
  - *What was found.* 131 pairs, listed in `pipeline/commodities/QA.md` with the two declarations and their codes. 114 of them are the sum of the two; the others are well above both. 128 have two codes for
    their cause, and hold 54.6 Mt more than the larger of their two declarations: 44.8 Mt of coal, 3.0 of sulphur, 2.4 of phosphate rock, 1.8 of wheat, 1.1 of steel, 1.0 of ferrous scrap and 0.6 of the
    other cargoes. The largest is coal from Australia to India, 58.2 Mt here: Australia declares 41.8 as HS 270112, India 41.3, nearly all as HS 270119. The three others are refined products, where both
    sides use one heading: two of them are estimates of the atlas from the declared value (rule 4 of section 1) that neither declaration supports, and the cause of the third is not established.
  - *Why the two codes are taken for the cause.* Of the 10,341 pairs of the cargoes that hold a single code of 1992, none is the sum of its two declarations. Of the 13,429 pairs of the cargoes that hold
    several, 203 are. No source says that such a pair is one cargo: it is the atlas's reading of the figures.
- **Pipeline gas tonnage** in customs data is often estimated from value. North American flows
  (Canada → US, US → Mexico) are understated about fivefold, so EIA bcm figures are used for
  production and consumption.

### Latest months, as declared by the reporter

The yearly flows end with a base year. For the lanes that one of the reporters of the layer declares, that reporter's own monthly customs statistics give a
second, fresher reading, shown beside the yearly flow on the lane page and on the commodity page. The reporters are the member states of the European Union
and the Union as a bloc (their imports, from Eurostat's Comext), the United States (its imports and its exports, from the monthly files of the Census Bureau) and
India (its imports, from UN Comtrade).

- **What the layer is.** A reading by reporter, not a reconciled flow: each series is what one reporting country (a member state of the Union,
  the Union as a bloc, the United States or India) declared as its imports from, or its exports to, one partner country, month by month. It is shown beside the yearly CEPII BACI figure and is
  never summed with it, subtracted from it or shown as a share of it: the yearly figure is CEPII BACI's reading of both sides' declarations after
  the cleaning rules below, the monthly one is a single side's declaration. It is called "as declared by the reporter"; a volume that the atlas converts to tonnes is called an Atlas estimate (see **Volume units**). The first
  month of the series is a constant of the reader (the first month of the window asked for), not the base year of the flows; the base year of a
  file is that of the lane file it sits beside, and it is the only field that moves when CEPII BACI does.
- **Sources and codes.** Eurostat's Comext database, dataset DS-045409, asked by reporter, product and partner through its JSON-stat interface,
  which needs no key. The codes asked for a group are the six-digit codes of its CEPII BACI group (`pipeline/trade/hs_map.py`), read in the
  nomenclature in force; where a code of the older nomenclature was split, `pipeline/trade/monthly_codes.py` names the heading or the children asked
  for instead, with the reason. The quantity is the net mass, all modes of transport, which Comext gives in hundreds of kilograms: the atlas converts
  it to thousand tonnes (one unit is a tenth of a tonne). A partner code that the atlas cannot name is listed by the reader with its tonnage and
  nothing of it is kept; the aggregates of Comext's partner dimension (totals inside and outside the Union, the world, stores and countries not
  specified) are not kept in the working file (the cuts of Eurostat's answers that the tests read keep them as received, see NOTICE.md). The places that the reader drops on purpose are of four kinds, each named with its reason in
  `pipeline/trade/monthly_codes.py` and listed with its weight in the report of each reading: the overseas departments of France and the territories of Spain outside
  the customs union, the territories of other countries that the atlas's country list has no entry for, the codes of countries that no longer exist, and the regions
  that are no country. The reader keeps every row of every partner that the table names, whatever the size of its series, so that
  the cache and the base-year sums of the comparison below hold the small series too.
- **A figure.** Imports by country of origin: Eurostat defines the partner of a record as "the country of origin for extra-EU imports and the country
  of consignment for intra-EU imports". A lane series is the pair of an importing member state and an origin outside the Union, for a lane of the
  atlas; a lane whose origin is inside the Union has no series for that reason. The bloc's series serve the commodity page: an origin is
  listed when the bloc's imports from it, over the whole window of the cache and all the codes of the group together, reach 1 kt (an Atlas assumption, so that an
  origin of a few hundred kilograms takes no place on the page), and at most twelve origins are listed, the ones among them with the largest sum over the twelve months that end with the bloc's latest month.
  The series of an origin under that total are in the cache, count in every sum and in the comparison with the yearly flows below, and are not listed on the
  page. A series with fewer than three months with a figure is not written and no other origin takes its place, so the table can list fewer than twelve origins while others reach that total. A month with no value in the answer is a month with no figure: Eurostat's answer cannot tell a flow that a member state keeps
  confidential from a month with no trade, and the atlas does not say which, so it writes no zero and the page says how many months a sum holds. A record whose net mass is
  zero is no figure either. The answers the atlas reads hold, for some reporters and groups, records with a zero quantity (the reporter gave the record and no
  quantity), and, for others, no record at all; the atlas treats both as a month with no figure, and a series that has no figure at all is not written. A month with
  no figure adds nothing to a sum and is never read as zero. **Values to the tonne.** Every value of a file is in thousand tonnes with three decimals (`dec` of the
  file), whatever the unit of the group's page: the sources give a quantity to the kilogram (the Bureau's and UN Comtrade's files) or in hundreds of kilograms to two
  decimals (Comext), so nothing is lost on the way, and a volume that the atlas converted by a density, which is an estimate, is stored under the same rule and printed
  to two significant digits. The page sums the stored values and rounds only to print.
- **The latest month of a reporter.** A reporter's `to` is the latest month it reported, not the last month of its series. For Eurostat (a member state, or the
  bloc, whose records are the aggregate's own) it is the latest month in which the cache holds any record of that reporter, over every code the atlas reads and whatever
  the quantity, and never later than the latest month of the group's own codes in the meta of the cache; for the Census Bureau it is the latest month whose file of the
  flow was read; for India the latest month the reading holds for the group. A series is cut after its last month with a figure, so it can be shorter than the window
  of its reporter, and a month past its end is a month with no figure: a lane that carries no cargo in a month is not a reporter that is late. The `to` of a file is the
  latest of the `to` of its reporters. A sum is over the twelve months that end with the reporter's `to`, and the origins of the bloc that reach the least total above are ranked
  by their sum over the twelve months that end with the bloc's latest month, the first twelve being kept (see **A figure**).
- **The lane block.** On the page of a lane that has a series, "Latest months" draws the series as bars, month by month to the reporter's own
  latest month, and prints three figures under the chart: the sum of the last twelve months, the sum of the base year as the same reporter
  declared it, and the change of the first against the second, an Atlas calc on the reporter's own figures (the sums are in the unit of the lane's
  page, converted by the atlas from thousand tonnes). A sum is the sum of the months that have a figure: a month with no figure adds nothing to it, and the sum is
  not left out because a month is missing (the Census Bureau's own year-to-date field is the sum of the months that have a record, and a month with no record adds
  nothing). A sum of fewer months than a whole year says how many of the twelve months it holds, as text under the figure, and a window with no month has no number:
  the cell says "none recorded" and that none of the twelve months has a figure. The change is printed when both windows hold at least one month and the base sum
  is above zero, and is otherwise "no figure"; its hover text says that both are sums of the months with a quantity recorded and gives the two counts when either is
  below twelve. The words "no figure" stay where a figure is truly absent for a reason other than no record: the months of a volume that the atlas converts (a month
  can lack a density while the Bureau recorded a quantity, so a window of such a reporter with no month reads "no figure", never "none recorded"), and the change when
  it cannot be computed. A line under the chart names the months with no quantity recorded, consecutive months as a range with their count when there are three or
  more, and for a reporter whose figures are an estimate of the atlas the months with no figure; on a lane with two reporters the line of each stands under its own strip of sums and carries the name of its
  reporter. Nothing is printed for a lane that has no series, or whose series has fewer than three months with a figure. The base year is that of the lane file the
  page reads: a monthly file built for another year prints the last twelve months alone, with no base year and no change. A series whose pair lies outside the band of
  the comparison (see **The band and the exceptions**) is followed by one sentence that compares the base-year figure of the reporter with the CEPII BACI figure of the
  pair; for UN Comtrade's net weights that the publisher estimated, a line gives the share of the mass that was estimated, for the last twelve months and for the base
  year. The cell of the base year is marked "same source": the sum of the same reporter. When the quantities of a reporter are a volume that the atlas converted to tonnes
  (an estimate), each sum is printed to two significant digits and so is the change, which is computed from the sums before they are rounded, as the hover text of the
  cell says. The ratio of the sentence of the comparison is printed with two decimals. Where the exports of the
  United States of a group count goods of foreign origin shipped out again (see **Domestic and foreign exports**), one sentence under the figures of the reporter says that
  the exports of those goods, which the Census Bureau records apart, are not counted here, and gives the year's totals of those goods and of the domestic exports, to all
  destinations, in the unit of the page, each preceded by "an estimated" when the group's quantity is a converted volume; it is printed for the reporter that carries the field
  (led by the reporter's name on a lane that two countries declare), and a reporter without the field has none. A figure in thousand tonnes is printed with one decimal, except that a figure under a twentieth of a thousand tonnes
  is printed to two significant digits, so that no figure other than zero reads as zero. The chart has a table for assistive technology, described in the section on assistive technology. When a group has a monthly
  file in the index and the file cannot be loaded, the place of the block holds the sentence "The latest months could not be loaded." in a status region that is in the page, empty, before the
  file is asked for; a lane or a group with no monthly file prints nothing, and neither does an index that cannot be loaded.
  These figures are never added to, subtracted from or shown as a share of the yearly CEPII BACI figure of the lane, which the page prints as before; the
  block's source line names the dataset, the latest month, the unit conversion and the date the dataset was accessed, and is followed by the disclaimer below.
- **The commodity block.** On the page of a commodity whose customs groups have a monthly file, a table folded to its title, "Latest months, as
  declared", gives for each such group the largest partners of the bloc as its member states declared them: the origins that the file keeps for
  the bloc, ordered by the sum of their last twelve months, the largest first (a tie is ordered by the partner's code). A partner with no month in those twelve has no
  sum and comes after the others, ordered by the sum of its base year. Each row prints a line of the last two years of the series, the sum of the last twelve months, the
  sum of the base year as the same reporter declared it and the change of the first against the second, an Atlas calc on the reporter's own figures; a sum is the sum of
  the months that have a figure. Under a sum of fewer months than a whole year, and of at least one, the row prints how many of the twelve months have a figure, without the word
  "months" (it is read aloud only, because the header of the column says what the twelve are), and a window with no month prints "none recorded" and no count under it, under the same rules as
  the lane block (the word "no figure" for a volume converted by the atlas and for a change that cannot be computed); the hover text of a sum and the row's accessible text
  hold the count with its word, a count of none included. A row whose pair lies outside the band of the comparison
  carries a double dagger beside its base-year figure, and the table's footnote, printed only when a row in view carries the mark, says that the base-year figure
  lies outside the usual range around the CEPII BACI figure of the pair and that the atlas does not establish why (the same words under a table of declared figures and under a table of
  volumes converted by the atlas), or, for a pair whose CEPII BACI figure has the warning on a cargo counted twice, says what that warning says; the sentence of the lane page, which names the CEPII BACI
  figure of the pair, is the mark's hover text and its accessible text, never the hover text of the cell alone. A phone's width leaves out the base-year column, with its mark and
  the footnote. A row of India whose net weights UN Comtrade estimated in part carries a dagger beside the partner's name, with the shares in its hover text and its accessible text. The
  page never adds the partners together: the series of a partner can lack a flow that the reporter keeps confidential, so the rows can add up to less
  than the reporter declares in all, and no total is printed. Under the table, the coverage line is an Atlas calc on the `cover` of the reporter:
  the share of the group's yearly tonnes in CEPII BACI whose importer is a member state and whose exporter is outside the Union, with the group's
  total in the unit of its page. It is printed even where that share is small, because the table speaks for no other pair, and the sentence says so (once on a page of several groups, under
  the first table whose reporter stands at the same end).
  The header of the base-year column reads "<year> as declared" for a reporter whose figures are the Census Bureau's mass or Comtrade's or Comext's net mass, and "<year>, same source" for one
  whose quantities are a volume converted by the atlas (the words "as declared" are not used of an estimate, for the atlas computed the figure), the row's accessible text says "against <year>, same source" in the
  same case, the change of such a row is printed to two significant digits, computed from the sums before they are rounded (the hover text says so), and the accessible name of the table ends with ", Atlas estimate". Under the table of the United
  States' exports of a group that carries the totals `foreign` (described under **Domestic and foreign exports**), the sentence about the goods of foreign origin shipped out again is printed once, as
  under a lane. When a group listed in the index has a file that cannot be loaded, the block holds "The latest months could not be loaded." in a status region of the page, and the other groups of the page are
  printed as before.
  A page with several groups has one table for each, headed by the name of the group; the group of coal has the same table on the page of thermal
  coal and on that of metallurgical coal, under its own name. A bloc with more than one reporter has one chip for each. The block is closed when the
  page opens; nothing of it is remembered or put in the address, and it offers no download.
- **What the files cover.** Which groups are read is the output of a rule, not a list: a group is read when a minimum number of its main lanes (`MIN_LANES` in
  `pipeline/trade/monthly_codes.py`) end in a member state of the Union with an origin outside it, and each of its codes can be written down for
  Comext; a group whose codes are a prefix of the nomenclature (steel) is left out. The groups built and the groups left out, with the reason for
  each, are listed in `pipeline/cache/monthly_trade_checks.json`. A code of the older nomenclature is asked for as it stands; where the dataset
  answers for it with no value in the base year of the lane file, or the code was split, the group is asked for as the four-digit heading, and only
  where the heading holds no code outside the group (the heading of the codes of coal holds briquettes of coal, and that of iron ore roasted
  pyrites, so neither is used as a prefix); a group with a code that does not answer is not built. The `cover` of the bloc in each file is an Atlas
  calc on the pairs file of the lane files: the share of the group's yearly tonnes whose importer is a member state of the Union and whose exporter
  is outside it, with the group's total in the unit of its page. It says how much of the yearly flow the monthly layer can speak for, not how much
  Comext declares.
- **The band and the exceptions.** The monthly files are compared with the yearly flow they sit beside only to catch a reading gone wrong, never
  to correct either. **The CEPII BACI side is the atlas's extract** of CEPII BACI (`pipeline/cache/baci_flows.csv.gz`, written by `pipeline/trade/extract_baci.py`), all
  modes of transport and before the cleaning rules. The extract keeps a pair of a group and a year when it holds at least 1,000 tonnes or USD 1 million, and leaves
  out the pairs that reach neither; `pipeline/cache/baci_group_totals.csv` holds the totals of each group and year before that cut. A row of CEPII BACI with a value and
  no quantity counts as nothing. CEPII BACI gives Taiwan the code it gives to "Other Asia" (the code that `CODE_FIX` of `pipeline/trade/clean.py` reads as Taiwan, here
  as everywhere in the atlas, through that one mapping), and the comparison reads it as Taiwan, so that the pairs of Taiwan are compared too.
  `pipeline/cache/monthly_trade_checks.json` holds, for each group and each reporter asked for, the sum the reporter declared for the base year (when each of its
  twelve months has a figure), the extract's sum of the same side, their ratio, and the pairs that are tested. **A pair is tested** when the larger of its two sides, the
  sum the reporter declared for the pair and the extract's figure, is at least the floor `PAIR_KT` of `pipeline/freight/build_lanes_monthly.py`. A pair that the extract
  does not hold has no ratio: it is listed with the sum the reporter declared and the note "not in the atlas's extract" (the extract leaves out the small pairs, so the
  note never says that CEPII BACI has no trade). **The band** is drawn from the ratios of the tested pairs whose extract figure is at least `PAIR_KT`, so that the pairs
  that only the reporter's side brings in are tested against the band and never move it. The Census Bureau's two flows, its exports and its imports, are one
  source with one band, drawn from the pairs of both, so that the two flows are judged by the same limits (a band is drawn when at least `MIN_PAIRS` pairs are in it, and none is drawn below that); the exports of a group whose figures are an estimate are tested
  against it and do not move it; every other source has its own band, and a band is never borrowed from another source. From the ratios the builder derives the
  quantiles and the band, the 10th and the 90th percentile, and lists the groups and the pairs outside it. The band is a regression detector, not a test against
  CEPII BACI: it is derived from the very data it is then used on, so it can only flag a change of the data (a code that Comext no longer answers, a month read wrong,
  a unit read wrong: a unit read wrong is a factor of 10, 100 or 1,000, which the reader also refuses on its own), and it does not say which of the two readings is
  right. The band is derived again at each build, and a later reading of the base year (the member states revise it) can move a group across its limit, so a group
  outside the band, or without a ratio, always carries a reason in the comparison file and the build never fails for one. The reason is the row of the
  table `EXCEPTIONS` of `pipeline/trade/monthly_codes.py` when the table has one for the group, which adds a fact that was read and types no figure of the data; otherwise
  it is the general statement that the declarations sum to less than the lower limit, or to more than the upper limit, of the band times the yearly
  CEPII BACI figure of the same pairs (or that the group has no ratio), and the entry says `named: false`. No reason claims a cause: each says that the
  atlas does not establish why. The builder prints the groups that carry the general statement at the end of its run, and the step of the monthly job
  puts their names in the note of the success of `build-customs-monthly`. For a series whose pair lies outside the band and is tested, the file carries `x`, the
  base-year sum the reporter declared for the pair divided by the extract's figure of the pair (two decimals), and `xk`, that figure in thousand tonnes (one decimal):
  both or neither. The page of the lane prints one sentence that names the CEPII BACI figure, "the atlas's extract, all modes", so it never reads as a comparison with
  the figure that the page prints above it (a lane that prints an estimate of the atlas as its yearly figure keeps its `x` for that reason). The sentence ends with "the atlas does not
  establish why", except on a lane whose own warning says that its yearly figure is probably counted twice or too high (check K15: ammonia from the United States to Morocco), where it says that instead.
  The footnote of the commodity page's table names such a pair by its partner and says the same of it.
- **Revisions and lag.** Eurostat's metadata page says of the monthly news release on international trade in goods, not of the dataset, that it is
  published "around 46 days after the reference month"; the atlas's reading of the dataset on 2 December 2026 held September 2026 as its latest month
  (August 2026 for some codes) and gave 13 November 2026 as the dataset's own update date. The same page says that "monthly data are generally
  considered final in October following the reference year" and that "previously published data and estimations are revised accordingly". The reader
  therefore asks for the whole window each time, and a code read again replaces all its rows: a revised figure replaces the earlier one and is not
  refused. It refuses an answer of another shape, an empty answer for a code that had rows, a latest month earlier than the cache's, an answer that has lost
  more than a tenth of the series that the cache holds for its code and that total 5 kt or more over the window, and a total that changed by a factor of two or more over the months both readings share (a unit read wrong is a factor of ten or
  more); a refused code keeps its earlier rows. These thresholds are assumptions of the atlas, not Eurostat's. The check of the series is made for each code on its own: it does not notice a series that
  totals less than 5 kt for the code and is gone from the answer (a series that reaches 5 kt only over the several codes of its group is one), nor up to a tenth of the larger ones. The before-and-after guard of the data files (see `docs/UPDATING.md`) holds a series
  of a member state that is a lane of the lane file, and refuses a rebuilt monthly file that has lost one; it holds no series of the bloc, whose listed origins come and go. Each file names the date its cache was
  read and the dataset's own update date.
- **Schedule and checks.** The reading is a step of the monthly job of the annual sources, which runs on the 15th of each month; a month that
  Eurostat publishes after the run is read at the next one, so the latest month on the site is behind the publisher's by a month or two. The step
  asks for each code once, slowly, and checks each answer before it replaces the rows of its code: the shape of the answer, that a code that had
  values does not answer none, that its latest month is not earlier than the cache's, that it keeps at least nine tenths of the series that the cache holds for its code and that total 5 kt or more over the window (a smaller series that is gone is not noticed), that its total does
  not change by a factor that only a unit read wrong would give, and that it has a value in the base year of the lane file. The thresholds are
  assumptions of the atlas, not Eurostat's, and are named constants at the top of `pipeline/trade/fetch_comext.py` (`SERIES_FLOOR_KT`, `KEEP_SHARE`,
  `UNIT_FACTOR`); the band of the comparison with the yearly flows (see **The band and the exceptions**) is a check of the build, not of the
  reading. A code that fails a check keeps its earlier rows and
  the page keeps showing them, with the dataset's update date and the date it was read that the file carries; a reading that fails changes no file
  and is recorded as a failure. The rebuilt files are validated by the step before the job's own checks see them, and put back when they fail, together with
  the reading they were built from, so that the files and the cache always agree and the page keeps the last good figures. A
  month with no figure adds nothing to a sum on the page and is never a zero, and a month that a reporter's series stops short of is a gap, not a decline. The
  freshness table of the About window dates this source a month later than the other monthly series (late from the eighteenth of the fourth month after its
  latest month, three days after the monthly reading, and not from the twenty-fifth of the second, where the series read every week are late), because the publisher's lag and the monthly reading add up.
- **Terms.** Eurostat's copyright notice (<https://ec.europa.eu/eurostat/web/main/help/copyright-notice>, read 1 December 2026) says: "Reuse of
  statistical data, metadata, publications, and other dissemination tools published on this website for commercial or non-commercial purposes is
  authorised provided the source is acknowledged." and "When reuse involves translations of publications or modifications to the data or text, this
  must be stated clearly to the end user of the information. A disclaimer regarding the non-responsibility of Eurostat shall be included." The atlas
  converts the unit and sums months and codes, which is a modification: "Eurostat is not responsible for the figures as converted and summed by the
  atlas." A customised version of a dataset is cited in the form the page gives, "Source: [Eurostat dataset datacode link], [access date]"; the
  address of the source line is the metadata page of the dataset, because the dataset's own page could not be read. The page excludes from commercial
  reuse data for countries other than the member states of the Union and of the European Free Trade Association and the acceding and candidate
  countries ("Examples are data for the United States of America, Japan or China."): the series here are declarations of member states in which a
  non-European country is only the partner, and the atlas reads the exception as concerning those countries' own statistics. The page's Austrian
  exception ("it is not allowed to sell export/import declared by Austria (concerning the above named commodity classifications)") concerns the
  Combined Nomenclature at eight digits and selling: the atlas reads six-digit codes and sells nothing. The repository keeps Eurostat's answers by
  month, reporter, product code and partner as received, in hundreds of kilograms, as the working file of the monthly reading (a description file
  beside it names the source), with the source acknowledged, and the lane files that the pages read (the atlas's own sums in thousands of tonnes).
  The working file leaves out the aggregates of Eurostat's partner dimension and the partners the atlas cannot name, and keeps every row of the others. The site offers no download, CSV or static page of these answers. The working file is
  `pipeline/cache/monthly_comext.csv.gz`, the lane files are under `data/freight/lanes-monthly`. The source is written beside the file, in the field `source` of
  `pipeline/cache/monthly_comext_meta.json`, in the form the notice gives, and the dates of access
  are in the field `read` of the same file. The owner decided on 3 December 2026 that the repository keeps Eurostat's answers as received, with the
  source acknowledged. That the page's exceptions do not concern these series (the data of other countries, because a non-European country is only the
  partner in these declarations of member states; Austria's data at the eight digits of the Combined Nomenclature, because the atlas reads six-digit
  codes and sells nothing) is the atlas's own reading of the notice, not Eurostat's. Whether a table by partner as a whole may be offered as a file is
  not settled by the page. Terms to be confirmed. The reading of the exceptions is a choice made without the owner, listed in PROGRESS.md.
- **US Census Bureau, monthly files.** The exports of the United States are read from the Bureau's monthly files of merchandise exports, one ZIP for
  each month, which need no key: a record is a Schedule B code of ten digits, a country of destination, a customs district and a month, with a
  quantity in the unit of the code. It is a second reporter of the layer, beside the member states of the Union: a series is what the United States
  declared as its exports to one country of destination, in net mass, and the same rules apply (a month with no figure adds nothing to a sum and is never zero, and
  the series is never added to the yearly CEPII BACI figure). The fields read are the code, the country, the mark of domestic or foreign export, the month and the quantity of the month, and,
  for the base year, the quantity from January to the month; the value fields of the file are not read and nothing of them is kept (the one exception, the vessel rows that give a density to a volume group, is under **Volume units**; for the tests the repository keeps a cut of the records of one monthly file, with every field as the Bureau gives it: `pipeline/tests/fixtures/census_export_records_2609.zip`, named in NOTICE.md). The layout is read
  from the file itself at each reading and checked against the positions the reader uses: a layout that differs refuses the file. **Domestic and foreign exports.**
  The Bureau marks each record of its export file as a domestic export (goods grown, produced or manufactured in the United States) or as a foreign export (goods of
  foreign origin that leave the United States again). A lane of the atlas starts in the country of origin, so only the domestic exports are added: to the sums of the months, to the sum of the base year, to the volume
  groups and to their vessel rows alike. What the foreign exports hold is totalled apart, by group, and kept in the meta of each file (`foreign`, in kilograms, for a group in mass; `foreign_volume`,
  in the file's own unit, for a volume group; the file of December also holds the year's, `year_foreign` and `year_foreign_volume`), so that the share left out can be said for each group (`pipeline/cache/monthly_census_meta.json`, for each export file, in kilograms and, for a volume group, in the file's own unit). The series of the atlas are the domestic exports only. For a group whose foreign exports reach, in the base year, the share of the Bureau's exports of the group that `FOREIGN_SHARE` in `pipeline/freight/build_lanes_monthly.py` names (an assumption of the atlas), the reporter of the group's monthly file also carries the two totals of that year, to all destinations, in thousand tonnes, in its field `foreign`: `b`, the foreign exports (`year_foreign` of the file of December), and `d`, the domestic exports (the cache's rows of the base year over every code of the Bureau's country file, the ones the atlas names and the ones it does not, because it is the Bureau's own total); the page says them, under the monthly block of a lane that starts in the United States and under the table of the United States' exports of a commodity page. A volume group has both totals converted with the factor of its reporter, so they are estimates; a group converted with the density of the vessel rows has the field only if it has one code, because the meta holds one quantity of foreign exports for the whole group (the run says so when it leaves the field out for that reason). Nothing else of the reporter changes: the series, the base-year sums, the band and `cover` are the domestic exports as before. The rule of the comparison with CEPII BACI is unchanged, a pair being tested only when the larger of its two sides is at least `PAIR_KT`, so a pair under it carries no comparison sentence however far its two figures are apart; where the foreign exports of a group are large, the page states the two totals beside the series; the atlas does not establish why a lane of the group shows a base-year figure far under the yearly CEPII BACI flow, and the row of the exceptions for the group says that too. A mark that is neither of the two refuses the file. The meta of a file read this way says `domestic`; a file
  of exports that the cache holds without it was read when both kinds were added, and a reading by hand reads it again. The imports have no such mark: an import record is of the country of origin. **Units of the Bureau's files.** The unit
  of a ten-digit code is the one the Bureau's concordance file gives, kept in `pipeline/cache/census_schedule_b.csv` with the file it was read from
  named in `pipeline/cache/census_reference_meta.json`; a six-digit code can hold both KG and T, so the unit is read for each ten-digit code and
  never for the six digits. KG is kilograms and T is tonnes: the atlas converts both to whole kilograms (a tonne is a thousand kilograms) and sums
  them over districts, for the domestic exports only. Every other unit (a number, a dozen, a gram, a content
  kilogram, a cubic metre, a barrel) is left out of the net mass and counted by group, by code in the tracked table and by record in the report of
  each reading; barrels and cubic metres are a volume and another reading (**Volume units**). A record that gives no quantity is no figure. A group is complete only if
  each of its codes has a code of the file that starts with it: where the nomenclature of the file split a code of the older one, `monthly_codes.py`
  names the heading or lists the prefix that no code starts with. **The base year and the revision.** The sum of the base year is read from the
  year-to-date fields of the December file, whose year is the calendar year. The Bureau posts a file again after its annual revision, so the
  base year is the revised one while the months of the year after it are first releases until the next revision; the reader asks each file's
  `Last-Modified` with a HEAD and reads a file again when it changed, and a file that fails a check keeps the rows the cache had. **The country table.**
  The Bureau's four-digit country codes carry no ISO column. `pipeline/cache/census_country_iso.csv` (code, name, ISO3, note) is built once from the
  file `COUNTRY.txt` by `pipeline/trade/census_countries.py`: a name written as the atlas writes it is matched, every other name is in an explicit
  table of exceptions or in the table of codes that name no country of the atlas (an aggregate, an area, an overseas department of France), and each
  code of the file is in the table, matched or with its note. The match is checked, not trusted: a test reads the codes of the pairs that the LPG
  page names and the countries the first mapping had wrong, and fails if a destination that carries a share of the exports of the United States in
  a group of the yearly flows (a share named in the test, an assumption of the atlas) has no Census code. **Terms.** The registry entry
  `census-trade-monthly` quotes, with their addresses and the dates they were revised and read, the Census Bureau's statement for users who create
  their own estimates from its data (they "should cite the Census Bureau as the source of the original data only"), its open government page and the
  sentence of its data products page. No page of the foreign-trade section that was read names a licence for the trade files, and the Bureau's
  question-and-answer site could not be reached, so the terms are not settled: the atlas reads the statement as concerning estimates made from the data,
  which its monthly sums are, cites the Bureau as the source of the original data, says that the sums and the conversions are its own, and offers
  no download of the values, which are served to draw the charts. The cache that the repository keeps holds the atlas's own sums of the Bureau's files and no record of them: kilograms by group, country and month, and by group and country for the base year (from the file of December); for crude oil, liquefied natural gas and liquefied petroleum gas, which the Bureau gives in barrels and cubic metres, the quantity in the file's own unit by group, ten-digit code, country and month, with the weight and quantity of the vessel rows by code in the meta of each file; the atlas adds the records over the customs districts, and no value in dollars is kept. Not endorsed or certified by the Census Bureau. This reading is a choice made without the owner, listed in PROGRESS.md.
- **The first load and the window.** The exports are read for the first time by hand, in sittings, with `pipeline/trade/fetch_census_monthly.py --load`: the
  robots file of the host first, the listing page once, a HEAD of each file, then the files the cache lacks, one file at a time and at least 3 seconds apart, each ZIP
  streamed into a temporary folder outside the repository, read member by member and deleted as soon as it was read; the free disk is checked before each file.
  The cache and its meta are written after each file, so a load that stops is started again and asks for nothing it already has. The window starts at the first
  month of the year after the base year of the lane files (a constant of the reader, an assumption of the atlas chosen after the time that one file takes to download was
  measured) and runs to the latest month the listing page names; the file of December of the base year is read as well, for its year-to-date
  fields, and none of its months is kept. The groups read are the output of a rule on the lane files (at least a stated number of main lanes that start in the
  United States, and a code of the group in kilograms or tonnes); a group with a code in another unit is not read, because the
  kilograms and tonnes read would be a part of the group that the atlas cannot measure. For each lane that starts in the United States, and for the twelve
  largest destinations of the group by the last twelve months, the layer holds the months of the cache and the sum of the base year as the Bureau declares it
  (`b`); the Bureau's country codes are mapped to the atlas's through the table above, and a code that names no country of the atlas is counted and kept out. A figure
  of the last twelve months is the sum of the months that have a figure, with the number of months said under it. **The comparison and the band.** The base year as declared is compared with
  the atlas's extract of the yearly CEPII BACI figure of the same pair, all modes, before the cleaning rules. The band is derived from the quantiles of the ratios of the Census pairs
  (the 10th and the 90th percentile of the tested pairs whose extract figure is at least a stated number of kilotonnes), the pairs of the imports included (the Bureau's two flows have one band), never borrowed from another reporter, and, like
  the band of Eurostat, it is a regression detector, not a test against CEPII BACI: it can only flag a change of the data. A group outside it carries the reason of its row in
  `monthly_codes.EXCEPTIONS` or, when it has none, the general statement for its side of the band (as for Eurostat); neither claims a cause; a pair outside it carries the line "the atlas does not establish why" with its ratio.
  The comparison file `pipeline/cache/monthly_trade_checks.json` holds the figures; none is typed here.
- **Revisions of the Census files.** The Bureau posts a file again after its annual revision, and the `Last-Modified` of a file says when it was last posted. Each
  reading asks a HEAD of every file of the window and of the file of December, and reads a file again when its `Last-Modified` is not the one the cache records: at
  most four files of each flow a run, the newest month first, so that the latest months are right first. A file that the site reports as not found, although its page names it or an
  earlier reading read it, is asked for once more in the same reading; when it still fails, its month keeps the figures that were read before and the reading goes on with the other files. The files posted again that a run does not read are listed `stale` in the
  meta, their months keep the figures of the file that was read before, and the source line of the lane block says "figures of the file read on" the date of that
  reading for such a month (with a title on the cell of the last twelve months that contains it). After the annual revision the window is read again over several
  runs. The base year is the one the file of December gave when it was read: it is the revised one only if that file was posted again after the revision, which its
  `Last-Modified` in the meta says, while the months of the year after the base year are first releases until the Bureau's next revision, so a change of the last twelve
  months against the base year can include the effect of a revision: the change is a comparison of two sums of one reporter's declarations, not of two equally mature readings.
- **Volume units.** The Bureau gives the quantity of crude oil in barrels (`BBL`) and that of liquefied natural gas and of liquefied petroleum gas in cubic metres
  (`M3`); a volume is not a net mass, and it becomes tonnes only through a density. For these three groups the reader (`pipeline/trade/fetch_census_monthly.py`) keeps the
  quantity in the file's own unit, by group, ten-digit code, country and month (and, from the file of December, for the year), in the columns `vol`, `unit` and `code`
  of `pipeline/cache/monthly_census.csv.gz`; the cache never holds a converted figure. The conversion is made by the builder (`pipeline/freight/build_lanes_monthly.py`),
  with a factor read from a file, never written in the code. **Crude oil** is converted at the barrels per tonne of `pipeline/cache/eia_barrels_per_tonne.json`, the file
  the commodity pages read, rounded to two decimals as those pages print and use it, so that the atlas has one crude oil density. The EIA publishes no such factor: it is the atlas's median, over 1980 to 1999, of the ratio of two series of the EIA for the United States' crude oil production, in barrels and in tonnes (the file names the two series, the years and the method), and the `how` of the reporter says so in those words, built from the fields of the file. It describes the country's production of those years, not the crude oil that it exports today. The Bureau's own vessel rows would give a density of the exports of each month, as they do for liquefied natural gas; the atlas does not use them for crude oil, so that the site has one crude oil density (a code with fewer than `MIN_VESSEL_ROWS` rows wholly by vessel has no density, and a code of crude oil can be in that case in a month). One measurement, made once on 3 December 2026 on one file, the Bureau's file for September 2026 (`EXDB2609.ZIP`): 42 domestic export records of crude oil were wholly by vessel, holding 97.3 % of the 122,532,558 barrels of the month and weighing 15,460 thousand tonnes over 119,262,822 barrels, which is 7.71 barrels per tonne; the atlas's 7.33 puts the month's estimate 5.2 % above the shipping weight of those records, and of the three codes of crude oil in that file one has no density and another has one row. The measurement is of one month and of the records wholly by vessel; it is not the atlas's factor and it changes nothing of it. **Liquefied natural gas and liquefied petroleum gas** are converted at the density of the Bureau's
  own vessel rows of the period the figure is for: the shipping weight of the cargo divided by its quantity, over the records whose whole value went by vessel (the file gives
  a weight for vessel and air cargo only, so a record with a part of its value by air is not used), taken for each ten-digit code and kept in `monthly_census_meta.json`
  with the number of records it rests on; a code with fewer records than a stated minimum (an assumption of the atlas, `MIN_VESSEL_ROWS`) has no density. For the base year
  of LPG the density is the one `pipeline/cache/us_lpg_volumes.json` holds for that year, which the yearly estimate of the LPG page reads, and is not worked out twice;
  for another year, or for LNG, it is the density of the year-to-date vessel rows of the file of December. **The density of one period is never applied to another**: a
  month, or the base year, is converted only if every code that has a quantity in it has a density of its own for that period; a period with a code short of one has no
  figure for the group, and the comparison file counts it. **The figure is an estimate of the atlas, not a conversion**: a density applied to the whole of a code is the
  density of the cargo that went by vessel, which the atlas takes for the whole of the code. It is labelled "Atlas estimate", printed with two significant digits,
  and its reporter says how it was made (`est` and `how` in the monthly file; `conv` on each series, `bbl` or `m3`); the sums and the change stay "Atlas calc". The band of the
  Census is the one of the groups read in a mass unit: a converted group is tested against it and, outside it, carries a reason as the other groups do (a row of `monthly_codes.EXCEPTIONS`, or the general statement). **Left
  out**: the refined products, for which the atlas holds no factor (`eia_barrels_per_tonne.json` has one for crude oil only); the groups with a code in a unit other than
  the one of their group; and the imports (their file has its own layout, and the denominator of "wholly by vessel" is not settled). A file read before these groups were
  asked for is read again for them by a reading by hand (`--live` or `--load`, status `volume`), and so is a file of exports read before only the domestic exports were kept
  (status `domestic`, see above; the volume groups are read again with it), never by the monthly step of the job, which reads the volume groups in
  the files it reads anyway and asks for no file because of them. The quantity and the vessel rows of a volume group are those of the domestic exports; the foreign
  exports of the group are totalled apart in the meta of the file, in the file's own unit. A list beside the list of published reporters (`PUBLISHED_VOLUME_GROUPS` in `pipeline/trade/monthly_codes.py`) names the volume groups whose series the builder writes into the files; a group it does not name is left out, with the reason in the comparison file, and the reader goes on reading all of them, so that adding a group to the list needs no new reading of any file. LPG is not named: the atlas converts a month of LPG only when every code of the group has enough rows wholly by vessel in that month's file to give a density, and one code of the group has them in a few months of the window only, so a series with a figure in those months would print "no quantity recorded" for months in which the Bureau did record a volume, which is false; the group stays out until the atlas has a density it can state for every month. This reading of the owner's decision on estimates, for a volume converted by a density, is a choice made without
  the owner, listed in PROGRESS.md.
- **Corn from the United States to Mexico.** The pair is the one that the audit and the lane's own note name. The lane page keeps the yearly CEPII BACI figure as it
  is (a figure of CEPII BACI is not touched; whether this pair should be corrected is the owner's question) and, in its block, prints the months the United States declares
  for the pair, the sum of the base year as it declares it and, because the pair lies outside the band, the line that gives the ratio of the two sums. Both sums and
  the ratio are read from the files (`data/freight/lanes-monthly/corn.json` and `pipeline/cache/monthly_trade_checks.json`), none is typed here, and the atlas does not
  establish why they differ. The same line stands on every pair that lies outside the band; this pair is named because the two sources differ by a large factor for
  it. This reading is a choice made without the owner, listed in PROGRESS.md.
- **The imports of the United States, and the lane with two reporters.** The Bureau's monthly files of merchandise imports (`IMDB<yy><mm>.ZIP`, no key) are read
  the way the exports are, one file at a time, in the same job and under the same pace, and make the United States a reporter of the layer as the importer:
  a series is what the United States declared as its imports from one country of origin, in net mass. The import file is another file, not the exports' with the
  direction turned: its records are laid out differently (another length, other positions), so the reader takes the layout from the `.STR` of each ZIP, checks it
  against the positions it reads for imports and refuses a file whose layout differs; it never assumes that the import layout is the export one. A record is a code
  of the Harmonized Tariff Schedule of the United States, not of Schedule B (the two tables of codes and units are not the same, and the table of the imports is
  `pipeline/cache/census_hts.csv`, written from the import file's own concordance; the Tariff Schedule gains and loses statistical suffixes from one edition and one revision to the next, so each file is read with its own concordance, the codes gained and lost are counted in the cache's meta, and only a code that both tables have with another unit is refused), a country of origin (the wording of the Bureau's listing page), a pair of
  districts and a rate provision, and the reader sums the records by group and country. The list of codes that the entry of a reporter names for the imports is the tracked table's, written from the concordance of one file: a file of another month can hold ten-digit codes that table lacks (a statistical suffix added under a code of the table), the reader takes such a file with its own table, and its sums include those codes while the list does not name them. **The quantity.** The file holds two first quantities for each record, that
  of general imports and that of imports for consumption, and they differ for some groups: the atlas reads the first quantity of general imports, an assumption
  that the owner can reverse; KG and T are the only units read, every other unit is left out and counted, and the value fields, the charges and the second
  quantities are not read. The Bureau's country codes of the two files are not the same list, so the table of countries is the union of both, with every code that
  names no country of the atlas counted. The import file has no mark of domestic or foreign: an import record is of its country of origin, and all are read. The base year is read from the year-to-date fields of the file of December, as for the exports. **The series.** A lane that
  ends in the United States has a series {United States, imports, origin} when the cache has the months of figures that every series needs, and so do the twelve
  largest origins of the group by the last twelve months; the groups read are the output of the same rule as the exports', with the United States as the destination
  of the main lanes. **The comparison.** The base year as the Bureau declares it is compared with the atlas's extract of the yearly CEPII BACI figure of the same side (the importer
  is the United States), with the band of the Bureau's two flows, drawn from the pairs of both and never Eurostat's; a group outside it carries the
  reason of its row in `monthly_codes.EXCEPTIONS` under the source `census-imports`, or the general statement for its side of the band, which states what was read and does not establish why. The comparison file
  `pipeline/cache/monthly_trade_checks.json` holds the figures under `census_imports`; none is typed here. **The lane with two reporters.** A lane from the United
  States to a member state of the Union has two declarations: what the member state declared as its imports and what the United States declared as its exports.
  The page draws one chart with two lines, the importer's solid and the exporter's dashed so that they are told apart without colour, each labelled "Declared by"
  and the country, with one readout, a row of sums for each country, one note and one source line for each. The note says that each country declares its own trade
  and that the two figures are not reconciled and are not averaged; the page never adds, subtracts, averages or reconciles them, and claims no cause for a
  difference. The disclaimer of Eurostat stands once, under Eurostat's figures; the Census's lines have none. A lane that ends in the United States has one
  declaration, the United States' as the importer, and is drawn as one-reporter lanes are. The files of the two flows can stop at different months; each series
  ends where its own file does, and the job names the older of the two latest months as the latest month of the source. This reading is a choice made without the
  owner, listed in PROGRESS.md.
- **UN Comtrade, India.** India is a reporter of the layer as the importer, read from UN Comtrade (monthly, HS, reporter 699, imports) and not from a file that
  anything refreshes: a free UN Comtrade account is needed for a reading by hand; the key is kept outside the repository and written in no file (a test searches
  the repository and the caches for it). A job on GitHub has no such key, so **nothing is scheduled**: `pipeline/trade/fetch_comtrade.py` refuses to run without `--by-hand` and refuses to run when `GITHUB_ACTIONS`
  is set, makes a capped number of requests in a sitting (`MAX_REQUESTS` in the reader, which `--max-requests` can lower and never raise), one at a time and at least ten seconds apart, and stops at the first refusal (401, 403, 429) or answer that is not
  JSON. A run with no key is refused by the service at its first request and stops there with a message. The page says so on every
  India block: the source line reads "read by hand on" and the day of the reading, and the About window's Data freshness tab shows nothing for it. **What is
  read.** The address asks for India's monthly imports of one code, all partners, twelve months at a time, with `partner2Code=0`, `motCode=0` and `customsCode=C00`
  (the total over countries of consignment, over every mode of transport and over every customs procedure); the first answer of a sitting shows whether the
  three filters and the window of twelve months are honoured, the reader keeps only the rows that pass the three filters whatever the service did, and the
  answer's own fields are the definition of a partner: `partnerCode` is the number of the partner, which the atlas turns into an ISO3 code through the table of
  CEPII BACI (`pipeline/cache/baci_country_codes.csv`) because the answer leaves `partnerISO` empty when no partner is asked for. The sample answer of one
  request that named a partner showed `partner2` giving countries of consignment: the atlas keeps the row whose `partner2Code` is 0, the World total, and never adds
  the rows of the countries of consignment to it. What is kept is the net weight (`netWgt`, in kilograms: never `qty`, whose unit varies, and nothing of the values
  in dollars), summed over the codes of a group by month and partner; a row whose net weight Comtrade marks as estimated (`isNetWgtEstimated`) is kept and counted by
  month in the meta of the cache, and its kilograms are kept apart as well, by group, month and partner, in the seventh column of the cache, `est` (the part of the figure that Comtrade
  estimated; the column is empty for a row that has none, and a cache of six columns is still read), so that the share of a figure that is an estimate of the reporter can be said. A row with no net weight is no figure. Comtrade's code 490, "Other Asia,
  nes", is the area that CEPII BACI names S19 and that the atlas reads as Taiwan (`clean.CODE_FIX`); the reader turns it into TWN the same way, and what Comtrade reports under it is Taiwan's. Any other area that no country or place of the atlas carries, India as its own
  partner and the World are dropped and listed with their weight in the meta. The codes are those of the Eurostat reading (the four-digit heading, asked once more, where a six-digit
  code answers with no value in the base year and the heading holds nothing outside the group), a group is written only when each of its codes was read and has a value in the base year, and the cache,
  `pipeline/cache/monthly_comtrade.csv.gz` with its `monthly_comtrade_meta.json`, holds the atlas's own sums only (whole kilograms by group, month and partner,
  fewer than 20,000 rows in all, a test fails above that), never a record as received; the answers as received stay under `raw/comtrade-monthly/`, which git ignores.
  **The series.** A lane that ends in India has a series {India, imports, origin} in thousand tonnes (kilograms over a million), and so do the twelve largest origins
  of the group by the last twelve months; the window starts with the first month of the base year, so the base year of a series is its own twelve months. The groups read are the
  output of a rule on the lane files: at least three main lanes that end in India, the energy groups first (the groups of one code first, so that a filter or a window that
  the service does not honour shows after three requests); the others only in a later sitting. **The comparison.** The base year as India declared it, when each of its
  twelve months has a figure, is compared with the atlas's extract of the yearly CEPII BACI figure of the same side, with a band of its own derived from the ratios of India's own pairs,
  never the bands of Eurostat or of the Census; a group outside it carries the reason of its row in `monthly_codes.EXCEPTIONS` under the source `comtrade`, or the general statement for its side of the band, which states what
  was read and does not establish why. Many pairs sit at a ratio of one; the atlas does not establish why. The comparison file `pipeline/cache/monthly_trade_checks.json`
  holds the figures under `comtrade`; none is typed here. **What it does not cover.** The atlas reads the months of India alone: it holds no monthly availability list for China, Japan, Korea, Canada, Australia or any other
  importer and reads none, so no lane to those countries has a block. **The lag.** The latest month on the site is the one of the last reading by hand, and the list of
  availability saved at that reading gives the day each month was released (`released` in `pipeline/cache/monthly_comtrade_meta.json`): the list read on 3 December 2026 gives
  28 July 2026 for April 2026, 20 August 2026 for May and June, 18 September 2026 for July and 30 October 2026 for August, so the latest months were released between 18 September
  and 30 October 2026, and the list shows that the earlier months came in no fixed order (the months of July and August 2025 were released on 10 February 2026). The block draws India's imports as one declaration, as a lane that ends in
  the United States does, with the source line "Source: UN Comtrade", the month, the day it was read by hand and "net weight of the declarations of India, summed by
  the atlas"; Eurostat's disclaimer stands under Eurostat's figures only. **Terms.** The registry entry `comtrade-monthly` holds the statement below, as `NOTICE.md` does. UN Comtrade's licence agreement
  (https://comtrade.un.org/en/license-agreement) was read on 3 December 2026 by a person logged in with a free account; the atlas's own requests to
  its page had been refused, and the page prints no date of revision. Section 5 of the agreement says: "Except as may otherwise be expressly permitted
  by applicable law, any copying, automated browsing or downloading, redistribution, publication, or commercial exploitation of any material contained
  on or otherwise made available to you on United Nations COMTRADE is strictly prohibited without the prior written permission of the United
  Nations."; the page directs requests for permission to "The Director of the United Nations Statistics Division". Section 11 counts the United
  Nations' policies on the use of UN Comtrade as part of the agreement: "This Usage Agreement, the standard Terms of Use for United Nations Web Sites,
  and any United Nations policies, including those of the United Nations Department of Economic and Social Affairs and United Nations Publications,
  relating to your operation of United Nations COMTRADE constitute the entire agreement and understanding between the United Nations and you with
  respect to the subject matter hereof, and supersede all previous written or oral agreements with respect to such subject matter." UN Comtrade's page
  "Read me first" says that the data may not be re-disseminated without prior written consent "subject to the clarification at Policy on use and
  re-dissemination", and its page on re-dissemination says for which uses "permission is not required" (both are quoted below). The page on
  re-dissemination (https://uncomtrade.org/docs/re-dissemination-of-data/, read in full on 1 December 2026) says "The license to distribute is not
  applied, and permission is not required for the following use cases: Publication of limited amounts of UN Comtrade data in a few tables, graphs,
  visualization in printed or digital platform, regardless for profit or not-for-profit purposes"; the page "Read me first"
  (https://uncomtrade.org/docs/read-me-first-disclaimer/) says that the data "may not be re-disseminated in any form without prior written consent of
  the United Nations Statistics Division subject to the clarification at Policy on use and re-dissemination". The United Nations' general terms of use
  (https://www.un.org/en/about-us/terms-of-use), which the agreement says apply in addition, were read on 3 December 2026 by a person, and the page
  prints no date; clause (a) says: "The United Nations grants permission to Users to visit the Site and to download and copy the information,
  documents and materials (collectively, “Materials”) from the Site for the User’s personal, non-commercial use, without any right to resell or
  redistribute them or to compile or create derivative works therefrom, subject to the terms and conditions outlined below, and also subject to more
  specific restrictions that may apply to specific Material within this Site." Neither the licence agreement nor the United Nations' general terms of
  use permits a publication; the only text read that says a use like the atlas's needs no permission is UN Comtrade's page on use and
  re-dissemination, and that this policy governs UN Comtrade's data (through section 11 of the agreement) is the atlas's reading, not UN Comtrade's.
  The atlas reads the page on re-dissemination as covering a chart and a short table on a lane page, and the table of India's origins under
  "Latest months, as declared" on a commodity page, of figures that it summed itself. The atlas shows
  these figures as a free, not-for-profit visualisation credited "Source: UN Comtrade.", relying on that policy page; it has neither asked for nor
  received a written permission of the United Nations, and the owner decided on 3 December 2026 not to ask for one. The agreement names "automated
  browsing or downloading" among what needs permission: the atlas reads UN Comtrade only through the interface (the API) that UN Comtrade gives to the
  holders of a key, with the key of a free account, by hand, one request at a time, at least ten seconds apart and at most forty requests in a
  sitting, and no job is scheduled; that this use of the key's own interface is within the licence is the atlas's reading, not a statement of UN
  Comtrade. The licence agreement and the general terms of use were read by a person in a browser on 3 December 2026 (the agreement logged in with a
  free account); the atlas's own requests had been refused (the agreement's page twice, on 1 and 2 December 2026; the robots file of the United
  Nations' site twice on 3 December 2026, so the atlas asked for no page of that site); UN Comtrade's pages on its subscription plans could not be
  read on 1 December 2026 and have not been read since. The repository keeps the atlas's sums by group, month and partner (for a group of one code,
  the net weight of that code), with the part of each figure that UN Comtrade marks as estimated kept apart, in a cache that a test holds under 20,000
  rows; the records as received stay in a folder that git ignores. No file, no download, no CSV and no stream of these figures is offered. That the
  monthly series of the lanes are "limited amounts" in the sense of the policy page, and the atlas such an application, remains the atlas's own
  reading, which only a written answer of UN Comtrade would settle. Terms to be confirmed. This reading is a choice made without the owner, listed in
  PROGRESS.md.

## 2. Seaborne or overland

Customs data do not say how a cargo travelled. Every pair of every year gets a mode from a rule,
`modes.mode_of(origin, destination, group, year)` in `pipeline/freight/modes.py`:

- **sea**: the pair trades by sea;
- **sea via a transit port** (`transit`): one end is landlocked and its cargo uses a foreign
  seaport (Kazakh crude through the CPC terminal at Novorossiysk, Zambian copper through Dar es
  Salaam);
- **sea and overland** (`mixed`): the trade moves both by sea and overland. Where a free source gives the
  split, the part by sea is counted as sea and the rest as land; where none does, the pair stays whole;
- **land**: overland, by pipeline, rail, road or river;
- **sea or land not known** (`unknown`): two countries of the European Union on the mainland, in a cargo that
  Eurostat's port statistics do not cover (below). No ship is drawn for it.

**Seaborne** means sea plus transit, with the part by sea of a pair whose split is known. The other mixed pairs, the
land pairs and the unknown ones are not seaborne: they are outside the seaborne totals, the lane shares and the
chokepoint shares.

**The rules, in order** (the first that matches wins):

1. **Single flows** (`FLOW_OVERRIDES`): iron ore Brazil → Argentina and Brazil → Uruguay is land (Corumbá ore by barge on
   the Paraguay–Paraná waterway; 3.84 and 1.38 Mt in 2024). In Uruguay the ore is loaded on ships for other countries. So are the
   refined products of Lithuania for Ukraine (0.77 Mt in 2024), which come by rail and by road, when the ports of the Danube take those of other sellers.
2. **Pseudo-places**: a pair with "Asia, not specified" at one end is seaborne by assumption and is
   never routed.
3. **Two countries of the European Union on the mainland, both with a coast**: Eurostat's port statistics give the
   part by sea of the year, or the mode is not known ("Sea or land between two countries of the European Union",
   below). The rules that follow and their lists therefore concern the other pairs only.
4. **LNG** (a product rule): an end without a coast is land. Between two coastal countries that are
   not land neighbours, LNG is sea. Between two coastal neighbours it is sea only when the exporter
   has a liquefaction terminal and the importer a regasification terminal (the atlas's own layer,
   `data/infrastructure/lng.geojson`, counted from each terminal's opening year; for the importers
   the layer lacks, the terminals named on the Wikipedia "List of LNG terminals"); otherwise it is
   read as pipeline gas declared under the LNG code, and is land. In 2024 Russia → China (8.28 Mt),
   Malaysia → Thailand (1.68 Mt) and Norway → Finland (1.01 Mt) are sea; 1.99 Mt of LNG-coded trade is
   land, among it Mozambique → South Africa (0.70 Mt, gas piped from Mozambique to Sasol's
   Sasolburg plant), the United Kingdom → Ireland and Vietnam → Cambodia (0.31 Mt each).
5. **Sea and overland** (`MIXED`, by ordered pair and cargo family): Russia → China for every family
   but LNG and softs, China → Russia for dry bulk and metals, the United States → Mexico for refined
   products, LPG, grain, vegetable oils and fertilisers, and Mexico → the United States for refined
   products and LPG. 304.4 Mt in 2024 on 83 pairs of a country pair and a group:
   Russia → China 241.2 Mt, the United States → Mexico 49.6 Mt, Mexico → the United States 10.9 Mt,
   China → Russia 2.7 Mt; by group, crude oil 108.5 Mt, coal 95.1 Mt, refined products 55.4 Mt, iron ore 9.1 Mt,
   corn 7.9 Mt. Since November 2026 the 2024 LPG pair United States → Mexico is not among them: its 9.33 Mt reported are 5.28 Mt,
   of which 3.81 Mt by sea and 1.47 Mt overland (`KNOWN_SPLIT`, below). Belarus → China potash is not a mixed
   pair: it is a seaborne pair, because the pages bound the rail share: Kommersant, reported by Reform.news
   in March 2026, gives 9% of the 11.6 Mt Belarus exported through Russia in 2025 as rail to China and
   the CIS countries together. The rail fact is in the Belarusian caveat (`potash-blr`), with its
   source and year; nothing is subtracted from the 2.9 Mt of 2024.
6. **Land neighbours** (a mainland border, see below): land, unless the pair is in `SEA_NEIGHBOURS`
   for the cargo family. A landlocked end with a land border is land.
7. **Sea outlets** (`SEA_OUTLET`): a landlocked exporter whose group is listed leaves by sea through
   a foreign port, to a coastal buyer or to a landlocked one outside its overland blocs: Kazakh crude
   (CPC pipeline to Novorossiysk; 63.0 Mt in 2024), Azerbaijani crude (BTC pipeline to Ceyhan;
   23.3 Mt), Belarusian potash (3.6 Mt, China included), Paraguayan soy and corn (Paraná–Paraguay waterway; 2.6 Mt)
   and Zambian copper (TAZARA railway to Dar es Salaam; 1.1 Mt).
8. **Two landlocked ends**: land.
9. **One landlocked end**: sea via a transit port when the two countries share no overland bloc
   (`BLOCS`), land otherwise.
10. **Default**: sea.

**Cargo families** (`FAMILY`): crude; refined products; LPG; LNG; dry bulk (iron ore, coal, bauxite,
alumina, manganese, copper, nickel and zinc ores, spodumene concentrate, and, since the sixth release, chromium ore and coke); grain (wheat, corn,
soybeans, soybean meal, rice, sugar, rapeseed, and, since the sixth release, barley, sorghum, sunflower seed, sunflower
meal, rapeseed meal and dried pulses); vegetable oils (soybean, palm, sunflower and rapeseed oil); fertilisers
(potash, potassium sulphate, phosphate rock, DAP, MAP, superphosphates, phosphoric acid, urea, ammonia, ammonium
nitrate and ammonium nitrate with limestone, UAN, ammonium sulphate, NPK, the two-nutrient compounds and sulphur: the mode of a pair depends on the borders and the ports, not on
whether the cargo is a solid or a liquid); metals (steel, ferrous scrap, pig iron and direct-reduced iron, the
ferro-chromium, ferro-manganese, silico-manganese and ferro-silicon (added in the sixth release), refined copper, aluminium, nickel intermediates,
ferro-nickel, lead concentrate, unwrought lead, zinc and tin, tin concentrate, cobalt, lithium
carbonate and hydroxide, rare earths, and uranium, which has no lanes); softs (coffee, cocoa,
cotton). Gold, silver and platinum-group metals get no mode ("mode not modelled"): much of it may
fly, but no source was read, so no mode is claimed. Their flows are listed in the tables, and the
map says that the atlas draws sea and overland lanes only. Uranium flows are listed with their
mode, not drawn as sea routes.

**The lists** are Atlas assumptions. Each entry carries its reason and, where a page was read, its
URL, returned with the mode; an entry without a URL is an unsourced assumption. 2024 tonnage:

- `SEA_NEIGHBOURS`: 30 pairs of neighbours that trade by sea, 220.9 Mt (the list holds one more entry,
  Malaysia–Singapore, which is not a neighbour pair in the base map and so never applies). The largest: China–India
  43.4 Mt (Himalayan border; Indian iron ore sails from the east coast), Indonesia–Malaysia 39.5 Mt,
  Mexico → United States crude 26.5 Mt (crude only), China–Vietnam 18.8 Mt, Norway–Sweden 13.3 Mt,
  China–Hong Kong 10.5 Mt, Colombia–Panama 8.3 Mt (no road crosses the Darién gap). Some entries are
  limited to a family: Ecuador–Peru and the United States–Mexico to crude.
- Land neighbours with a stated reason (`LAND_NOTES`): Canada–United States crude and refined products 265.2 Mt (pipelines and
  rail; part may sail from the Trans Mountain pipeline's Westridge terminal, in a share not known),
  India → Bangladesh refined products 1.8 Mt (India–Bangladesh Friendship Pipeline).
- `MIXED` and `SEA_OUTLET`: rules 5 and 7 above.
- A mixed pair-year whose split a source measures (`KNOWN_SPLIT`): the United States → Mexico LPG pair in 2024, 72% by sea. The US Census
  Bureau's export detail file gives a shipping weight for the cargo that went by vessel only (3.81 Mt) and no weight for the other modes, which it
  does not name; the total tonnage of the pair is its quantity (10.43 million m3) times its density (cleaning rule 10), 5.28 Mt, so the share by
  sea is 72% (by value, 72%: the file's vessel value over its total value, which does not need the density). `mode_of(o, d, group, year)` returns it
  for that year only; the lane builders cut the pair into two rows that add up to its tonnage, 3.81 Mt by sea (mode sea: the lane, the seaborne totals,
  the chokepoint estimates, the corridor volumes and the country pages read it) and 1.47 Mt overland (mode land), after the checks and the caveats,
  which read the pair as one row. The lane keeps its history in all modes, as the years before (its chart, its change on the year and a past year's figure say "all modes"), and its note
  says the share, its source and what the other years are, from the flags of the row (the customs total for all modes before 2021, the atlas's estimate for all modes
  from EIA's volume for 2021 to 2023, and in none of those years the split by mode). Because the split is known for 2024 only, the seaborne LPG
  series breaks between 2023 and 2024 (3.81 Mt of the rise from 117.0 to 129.5 Mt is this pair moving from the mixed series to the sea series): the lane
  file's `breakNote`, built from the data, says so where the seaborne figure and the lane table's footer are printed. The estimated share of the seaborne
  tonnage tells the two bases apart (`estVol`, from a volume in the United States' own export statistics, against the rest, from the declared value), as
  the history chart's notes do (`histVolume`) and as the source line under it, which names the Census Bureau and EIA for the years of the estimate (`histSrc`). The rest is read as overland; the file does not say which mode carried it.
  The pairs file keeps one row for the pair, the part by sea, and lists the overland part (`rest`), which the country pages count as land and, like the row of its pair, as an Atlas estimate (the freight block and the balance block of a country page give the same estimated tonnes of the same total). The flow of the Main flows table carries the share by sea (`seaShare`), which the row, its tooltip and the CSV print in the mode; the other mixed flows keep "split not known". When it was added, the sea part raised the 2024
  seaborne LPG total from 125.8 to 129.6 Mt: the corridor shares of the LPG routes and the shares of the 13 LPG passage estimates fell by 0.1 to 1.0 points (Panama
  33.1% to 32.1%, Malacca 15.2% to 14.8%) with the tonnages unchanged. The two more LPG corridors (within the Mediterranean, and western Canada to Japan and Korea) that the group would need to reach the target share are not generated: the caps are
  full of routes of the last release, which stay (`gen-sugar-sea-sea` is one of them), and the smallest main LPG lane (Qatar → Philippines) stays in the main set: a published
  route or lane is never put out by a cap (section 3, "Lane selection" and "Generated corridors").
- Overland blocs (`BLOCS`): Europe (with Russia, Belarus, Ukraine, Moldova and Turkey), the
  1520 mm broad-gauge rail network (the former Soviet Union, Finland, Mongolia, and Poland as an
  assumption), Southern, East and West Africa, South America, South Asia, mainland Southeast Asia,
  and Mongolia with China and Russia. Two countries in one bloc trade overland by default.

**Sea or land between two countries of the European Union** (`pipeline/trade/eu_sea.py`). Nineteen countries of the
European Union are on the mainland and have a coast. Two of them can trade by road, rail, river, pipeline or sea, and
customs data do not say which. Eurostat's port statistics do for seven types of cargo: every quarter each maritime
country declares the tonnes that its main ports loaded and unloaded, by partner country and by type (tables
`mar_go_qm`, one per country, 2005 to 2025, read on 29 December 2026; source `eurostat-maritime`). Ireland, Malta and
Cyprus are islands, so their trade is by sea; Austria, Czechia, Hungary, Luxembourg and Slovakia have no port and keep the
rules above.

| Type of cargo in Eurostat's tables | Groups of the atlas |
|---|---|
| Crude oil (`LBK_COIL`) | crude oil |
| Oil products (`LBK_ROIL`) | refined products |
| Liquefied gas (`LBK_LGAS`) | LPG, LNG |
| Ores (`DBK_ORES`) | iron ore, manganese, chromium, copper, zinc, lead, nickel and tin ores, bauxite, ferrous scrap |
| Coal (`DBK_COAL`) | coal, coke |
| Agricultural products (`DBK_PAGR`) | wheat, corn, barley, sorghum, rice, soybeans, rapeseed, sunflower seed, pulses |
| Iron and steel products (`OTH_IS`) | steel |

Eurostat's manual (version 4.7, July 2026, pages 45 and 49, https://ec.europa.eu/eurostat/documents/d/transport/reference-manual-maritime-july-2026)
puts bulk scrap with the ores and coke with the coal, and names grain, soya and tapioca as agricultural products. It names no
type for meals, vegetable oils, sugar, fertilisers, alumina, the metals other than steel, or the softs.

- **Tonnage by sea** of a pair, a type and a year: the larger of what the exporter's ports say they loaded for the importer
  and what the importer's ports say they unloaded from the exporter, over the four quarters.
- **Share by sea**: that tonnage over the customs tonnage of all the groups of the type in the pair, 100% at most. Each group of
  the type takes the share of the type. Under 0.5% the pair is read as overland, from 99.5% as sea.
- **Overland**: a type that at least one of the two countries declares in that year, with no tonnage for the pair. The rest of a
  pair that sails in part is counted with it. Some of that rest can have sailed through a port of a third country.
- **Not known**: a group with no type, or a type that neither country declares in the year. The site writes "sea or land not
  known", draws an arc between the two countries and no ship, and leaves the tonnage out of the seaborne totals, also between
  two neighbours.
- **Swedish iron ore** also leaves through Narvik, in Norway (LKAB,
  https://lkab.com/en/what-we-do/from-mine-to-port/, read on 29 December 2026): the ore that this port loaded for a country of the
  European Union, a row of its own in Norway's table (read on 30 December 2026), is added to Sweden's figure. All of it is read as Swedish. For Germany in 2024: 3.03 Mt at
  Narvik and 0.31 Mt in Sweden's ports, 77% of the 4.33 Mt in customs data. The lanes of the buyers that Narvik serves start there
  ("Sea via a transit port", below).

In 2024 these pairs traded 346.5 Mt in the groups of the lanes: 111.4 Mt by sea, 187.3 Mt overland and 47.8 Mt not known (sugar 4.5 Mt,
ammonium nitrate with limestone 4.5 Mt and soybean meal 4.3 Mt first). Italy → Germany steel (2.08 Mt) is overland: neither country's ports
declare any. Germany → Italy steel is 29% by sea (553 kt declared by the German ports, 434 kt by the Italian ones, of 1.93 Mt), Spain → Italy
steel 72%, Netherlands → Germany refined products 15%. By type, the part by sea is 54% for oil products, 51% for ores and scrap, 41% for liquefied
gas, 31% for grain, 25% for coal and coke, 19% for steel and 8% for crude oil, most of which goes by pipeline.

What the share cannot say: a port counts a cargo by the port where that ship loaded it, so a cargo of a third country that changes ship in
Rotterdam is in the Dutch figure, and the share is the most that can have sailed between the two countries. Only main ports declare
partners (a million tonnes a year or more). A blank is "no data", with nil and withheld not told apart: it counts as nothing only
for a country that declares the type that year. Estonia declares totals only and Belgium neither crude oil nor gas since 2007: the
partner's declaration is read. Steel in containers or on lorries is counted elsewhere. Eurostat revises its quarters. Eurostat is not
responsible for the figures as converted and summed by the atlas.

The yearly sums are in `pipeline/cache/eu_sea_t.csv` and the shares, with the customs tonnes, in `pipeline/cache/eu_sea_share.csv` (written by `build_lanes.py`).
A lane between two of these countries carries `seaSrc`: its flow and its whole history are the part by sea, year by year. The pairs file keeps one
row per pair, the part by sea, and lists the other part in `rest` with the source of the split.

**Borders and coasts** come from the Natural Earth country topology (`pipeline/geo/adjacency.py`):
an arc shared by two countries is a border, an arc used by one country is coast, and a Caspian
coastline does not count as ocean access. Only mainland borders count: French Guiana's borders
with Brazil and Suriname are listed as overseas borders and do not make France their neighbour.
Places that BACI reports but the base map has no polygon for are listed in
`pipeline/geo/places_extra.json`: Gibraltar, Bonaire, Sint Eustatius and Saba, Christmas Island,
Tokelau, the former Netherlands Antilles, Serbia and Montenegro, Mayotte and the Cocos (Keeling)
Islands, all coastal, and the pseudo-place "Asia, not specified". The site names them from
`data/countries/places.json` and shows them as plain text, not as country pages.
These are the borders of the map's default view (see "The map: boundaries and territories" below): a territory
that the base map draws as a shape of its own (Kosovo, Somaliland, Northern Cyprus) has neighbours of its own and so
changes the neighbours of the countries around it.

**2024 by mode** (71 lane groups, 36,072 pairs, 9,655.0 Mt): sea 8,036.9 Mt (23,706 pairs), sea via a
transit port 185.5 Mt (2,725 pairs), sea and overland with the split known 179.9 Mt (625 pairs: 48.8 Mt by sea, 131.1 Mt overland), sea and
overland with the split not known 304.4 Mt (83 pairs), land 900.6 Mt (6,595 pairs), sea or land not known 47.8 Mt (2,338
pairs). Seaborne: 8,271.2 Mt. (Before Eurostat's port statistics were read, in release 22: 8,297.8 Mt seaborne. In the fifth release: 42 groups, 25,847 pairs, 9,154.1 Mt and 7,923.3 Mt seaborne, before the groups of the sixth release were added:
ten of fertilisers and sulphur, eight of grains, oilseeds and pulses, nine of metal bulks and two more fertiliser groups
(ammonium nitrate with limestone and the two-nutrient compounds). Belarusian potash to China, 2.9 Mt, is sea via a transit port.
Since the sixth release 1.6 Mt of Mozambique's coke is out of the 2024 frame.)

**Sea via a transit port.** The foreign port of a landlocked country is gateway data
(`TRANSIT` in `pipeline/freight/gateways/energy.py`), one sourced row per country and cargo (a customs
group or a cargo family) or a default row. 27 countries have one; three of them have a coast (Bosnia and Herzegovina, DR Congo and, for its iron ore only, Sweden). 23 were in the first list: Austria and Czechia (crude: Trieste, Transalpine
Pipeline), Hungary and Serbia (crude: Omišalj, Adria pipeline), Kazakhstan (crude: CPC terminal,
Novorossiysk, a port in Russia), Azerbaijan (crude: Ceyhan, BTC pipeline), Chad (crude: Kribi),
South Sudan (crude: Port Sudan), Czechia (other cargo: Hamburg), Switzerland (Rotterdam), Uganda and
Rwanda (Mombasa), Zambia, Malawi, Burundi and DR Congo (Dar es Salaam), Zimbabwe (Beira), Ethiopia
(Djibouti), Burkina Faso and Mali (Abidjan), Niger (Cotonou), Nepal and Bhutan (Kolkata), and
Bosnia and Herzegovina, whose short coast has no port of its own (Ploče). Each of these rows cites a
Wikipedia article, except those of DR Congo's refined copper, cobalt and copper concentrate, which cite trade press pages
read in December 2026. Sweden's row sends its iron ore to Narvik, in Norway, the port of the mining company LKAB on the ocean, except for the buyers that load at Lulea: Greece,
the United States, Canada, Malaysia and the countries of the Baltic Sea other than Germany. LKAB's page names the two ports and not the buyers. Its letters to the Swedish government of
3 October 2017 and 29 December 2025 say that Lulea serves the steel company SSAB and the customers of the Baltic Sea, and Eurostat's port statistics of 2024 settle the
others (dry bulk loaded at Narvik and at Lulea: 3.0 and 0.3 Mt for Germany, 3.5 and 0.3 for the Netherlands, 1.7 and none for Saudi Arabia, none and 2.6 for Finland).
A buyer with no ship in the tables of 2024 takes the port of its last ships (Canada and Malaysia: Lulea, in 2023), and Narvik when there is none. The row holds for the ore
that Sweden sells: what it buys lands in Sweden.
Pages read on 23 November 2026 gave rows to three more countries,
Belarus, Paraguay and Botswana, and new cargo rows to four that had one, Austria, Hungary, Serbia and
Kazakhstan: Belarus (fertilisers: St Petersburg, for the Bronka and St Petersburg terminals, from an
OSW commentary of November 2024 and a Reform.news report of Kommersant's 2025 figures), Kazakhstan
(coal: from a Kpler note of February 2025), Paraguay (soy and corn: from a Bolsa de Comercio de
Rosario note of April 2017 on the grain coming down the Paraná–Paraguay waterway in transit in
2016), Austria and Hungary (other cargo: Koper, Port of Koper article), Serbia (other cargo:
Constanța, Port of Constanța article, Danube traffic) and Botswana (Walvis Bay, Walvis Bay article).
A row holds only what its page says: the Kazakh coal row
names the two buyers of the page, Morocco (Ust-Luga) and the member states of the EU (one of Ust-Luga
and Novorossiysk, the page's chart of the EU trade naming both, no split), so Kazakh coal for Turkey,
Israel, India, Taiwan, Japan and the other buyers, and the other dry bulk of Kazakhstan, have no row.
The Paraguayan rows follow the cargo the page counts at each outlet, with its 2016 figures: soybean
meal at Rosario (1.30 Mt) or Nueva Palmira in Uruguay (about 722,000 t of Paraguay and Bolivia), drawn
at Rosario; soybeans at Nueva Palmira (nearly 1.7 Mt of Paraguay and Bolivia) or Rosario (767,000 t),
drawn at Nueva Palmira; corn at Nueva Palmira (294,000 t); soybean oil at Rosario (590,000 t). Wheat,
rice and sugar of Paraguay are on no page and have no row. Nueva Palmira is placed at the coordinates
of its Wikipedia page. The Belarusian row names potash: for the other fertilisers of Belarus its port
is published as a general port of the country, not as a page that names the cargo, and so are the
default rows. Slovakia has no row although the Constanța article names it: a
default row would also send its crude imports there. A transit pair is routed from or to that port
and the site writes "sea via" the port. A seaborne pair whose landlocked end has no sourced row
(Central Asian products, potash and urea of Uzbekistan and Turkmenistan, Kazakh products, Slovak
and Bolivian trade, and Kazakh coal for the buyers the Kpler page does not name, among them: 40.6 Mt in
2024; in the 42 groups of the fifth release, 31.4 Mt, and 47.7 Mt before the rows read on 23 November 2026) stays in the seaborne
totals but is not routed and has no lane.

**Sea and overland.** A mixed pair's tonnage is the customs total for all modes. It is kept out of
the seaborne totals and the chokepoint shares; the lane files publish it per year in `mixed`, and a
mixed pair at or above the floor of its group is drawn as a dashed lane on its sea route, with no
share of seaborne trade (a total of all modes over a sea total would mix two bases). The commodity
page says, for example, "95.1 Mt whose split between sea and land is not known are not in
it" under the seaborne coal figure.

**Change from the earlier rule.** The earlier rule classed every pair of coastal non-neighbours as
sea, every pair of neighbours as land unless it was one of 24 sea-neighbour pairs valid for every
cargo, and every landlocked end as land except five sea outlets. Seaborne 2024 tonnage by group,
earlier rule then the present one as it stood before the sea part of LPG and Eurostat's split, for the groups that moved by
1 Mt or more (Mt): iron ore 1,594.7 →
1,635.5; crude oil 1,861.2 → 1,874.4; coal 1,364.4 → 1,377.3; LNG 360.0 → 369.2; potash 39.1 → 41.9;
phosphate rock 32.4 → 34.3; DAP 16.3 → 17.5; urea 47.4 → 48.6; refined products 1,007.4 → 960.6; steel
299.0 → 287.0; corn 159.3 → 149.4; LPG 135.0 → 125.8; wheat 175.0 → 167.3; soybeans 159.7 → 157.2;
soybean meal 62.5 → 61.4; rapeseed 21.0 → 20.0. Copper concentrate (28.8 → 37.2 Mt) moved because of
cleaning rule 8, not of the mode rule. The 32 groups of the earlier rule total 7,893.0 Mt before and
7,897.9 Mt after it (7,887.5 Mt today); ferro-nickel (10.0 Mt today) and spodumene concentrate (5.0 Mt) are new groups.

**Change in release 23.** Two mainland countries of the European Union that are not neighbours were read as trading by sea, whatever
the cargo (Italian steel for Germany was drawn as a voyage of 2,513 nm), and two neighbours as trading overland. Both now follow
Eurostat's port statistics.

## 3. Lanes and routes

Built by `pipeline/freight/build_lanes.py` (lanes and pairs) and `pipeline/freight/build_freight.py`
(benchmark routes), with the routing of `pipeline/freight/routing.py`.

- **Lane selection** (latest year first). For each commodity group and the latest year:
  - the **main set**: every seaborne pair at or above the group's floor, largest first, up to the
    group's cap. The floor is 0.05 Mt (0.02 Mt for coffee, cocoa, cotton, nickel intermediates,
    refined copper, zinc and lead concentrate; 0.03 Mt for aluminium and soybean oil; 0.015 Mt for
    unwrought zinc and 0.01 Mt for unwrought lead, spread over hundreds of small pairs; 0.005 Mt for
    lithium carbonate and hydroxide, 0.002 Mt for tin concentrate, cobalt and rare earths and 0.001 Mt
    for unwrought tin, which trade in parcels of a few thousand tonnes). The caps run from 20
    lanes (nickel ore, spodumene concentrate, tin concentrate, cobalt) to 150 (refined products,
    steel); they are in `CAP`. A main lane of the last release stays in the main set while its pair is still a routed seaborne
    pair at or above the floor, whatever the cap: the ids of the main lanes of the last release are in `pipeline/freight/released_ids.json`
    (written at each release by `pipeline/freight/release_ids.py`, from the published lane files), the cap counts them, and the other
    pairs take the places that are left, largest first. Without that rule a pair that moved from the mixed lanes, which the cap does not count,
    to the sea lanes could push the last lane of its group out although nothing on that lane's side had moved. A group under 1 Mt of seaborne trade a year (unwrought tin, tin concentrate,
    cobalt, lithium chemicals, rare earths) is published in kt with one decimal (the lane file's `unit`),
    as its commodity page prints it, and the lane page, the lane table, the Route finder and the
    chokepoint lists print it in kt too; its pairs file's seaborne total is the sum before rounding, up to 0.4 kt from the
    sum of its published rows.
    Where figures of several groups are compared or summed (the width of the lanes on the map, the
    lanes of a country, a commodity with groups in both units), they are taken in Mt.
    No lane from the wrong coast: many minor-metal ports have no page
    for the cargo, so for these eight groups, and for scrap, pig iron, direct-reduced iron and the four ferro-alloys, a pair
    whose route is more than 1.8 times the great-circle
    distance of its two ports is not routed when an end's port has no page that names the cargo and
    either another port of that country in the atlas's tables reaches the other end in under 60% of the
    distance (Russian lead concentrate and cobalt for China and Korea from Novorossiysk, Saudi lead for
    the Emirates from Jeddah, Spanish metal for northern Europe from Valencia; French metal now has Le Havre), or no page
    names a port and the point used is only the seaport nearest to the centre of the country: 0.3 Mt of seaborne pairs in 2024, and the 0.37 Mt mixed Russia → China lead concentrate.
    For the general-cargo minor metals, a row that names containers or general cargo at a port is a
    general port of the country, not a page that names the cargo; a row that names the metal keeps it.
    The minor metals (lead, zinc and tin metal, tin concentrate, cobalt, lithium chemicals, rare
    earths) sail as general cargo: container first, Handysize second, like refined copper; lead
    concentrate takes the classes of zinc concentrate (Supramax, Handysize).
    The mixed pairs at or above the floor are added outside the cap, drawn dashed;
  - the **history set**: for 2005, 2010, 2015, 2019 and the three years before the latest, the 10
    largest seaborne pairs of that year that are not in the main set and hold at least 1% of the
    year's seaborne tonnes, so that a past year shows the lanes that later shrank (Russia to Europe);
  - the **remainder** (`rest`): per exporter, the seaborne tonnes of the latest year that are on no
    main lane, with the number of pairs, shown as the last rows of the lane table ("Other
    destinations").
  - A pair without two gateways, whose gateways are the same port, or whose route is under 50 nm
    gets no lane; it stays in the pairs table.
  - The map draws the main set when no year is chosen, and every lane with a figure in a chosen
    past year. The Route finder, the lane table, the lane counters and the country pages use the
    main set.
  - 2024: 3,653 main seaborne lanes, 48 mixed lanes and 589 history lanes over 71 groups (2,617, 35 and 271 over the 42
    groups of the fifth release); the main lanes carry 85.2% of 2024 seaborne
    tonnes. The share per group is the `coverage` of each lane file: 90% or more for iron ore, coal,
    bauxite, LNG, soybeans, manganese, LPG, corn and cobalt, among others; lowest for refined products (58.2%), unwrought
    tin (59.8%), unwrought zinc (65.3%), unwrought lead (65.6%), cocoa (66.9%), silico-manganese (68.0%), potassium
    sulphate (68.3%), dried pulses (68.4%), ferro-chromium (68.7%), aluminium (68.7%), steel (68.9%), NPK (69.2%) and
    ferro-silicon (69.8%); potash reads 82.0% (73.7% before the
    Belarusian transit row). The ferro-alloys, which trade in parcels of a few thousand tonnes over hundreds of pairs, have a
    lower floor than the default 0.05 Mt (0.02 Mt for ferro-manganese and silico-manganese, 0.005 Mt for ferro-silicon, `FLOOR` of
    `build_lanes.py`) so that their main set reaches 63% of their seaborne tonnes; the other ferro-alloys (the alloys of seven
    customs codes, 0.53 Mt by sea or via a transit port over 338 pairs, of 0.69 Mt over 483 pairs in all modes: from the cleaned frame that the lane builder reads, with the mode rule of the other ferro-alloys, since this group has no pairs file) would need 34 lanes for 63% of so small a trade and have tables and no lanes. Where trade is spread over thousands of pairs, the pairs table answers.
- **The pairs table** (`data/freight/pairs/<group>.json`) holds every pair of the latest year that
  the customs extract keeps (1,000 t or USD 1 million and more), whatever its mode: 36,072 pairs in
  2024. Each row gives the tonnage (kt: whole above 1 Mt, one decimal below), the mode, the two
  ports, the distance, the primary vessel class, the passages it has to cross and those it may
  cross (bit masks over the file's list of gates), and flags: tonnage estimated from value, caveat,
  main lane, check finding, and a port in the United States chosen by the customs records of that very trade (bit 64 of `f`;
  `customs` gives the statistic, its year and the month it was read). A seaborne pair "not drawn on the map" is one without a main lane
  (1,228.8 Mt in 2024); a pair "not routed" has no route at all (73.7 Mt in 2024: 40.6 Mt because a
  landlocked end has no sourced transit port, 27.9 Mt because there is no sea route or it is under
  50 nm, almost all of it refined products between Malaysia and Singapore, both ways, 1.4 Mt because an end has no gateway, 3.9 Mt
  because the port of a country is on the other coast from its partner or only the nearest seaport, on a long detour, is left:
  2.6 Mt of ferrous scrap, 0.4 Mt of direct-reduced iron and 0.3 Mt each of pig iron, of the four ferro-alloys and of the
  minor-metal groups). Singapore's refined products for Malaysia (12.4 Mt) had a route until release 22, to a port farther north: they are read as landing at Pengerang, across the strait. The atlas gives Turkey the ports of its two steel works for scrap, pig iron and direct-reduced iron (below), not
  its general port Mersin alone, which is on the other coast from the Black Sea: so the Black Sea flows to Turkey (Russian pig iron 937 kt,
  Romanian scrap 910 kt, Russian scrap 614 kt and direct-reduced iron 506 kt, among others) are routed, not refused as "port on the other
  coast"; 64.2 Mt, 47.7 Mt of it for want of a transit port, before the rows read on 23 November 2026).
- **The Route finder** reads the pairs files of the commodity's groups, so it never says "no flow" for
  a pair that customs data record. It can start from the origin or from the destination, and
  answers in one of seven ways: a drawn lane (with its ports, passages, alternatives and caveat); a
  sea pair not drawn on the map (below the lanes shown for the commodity); a pair that moves by sea
  and overland with the split not known; an overland or pipeline pair; a pair whose sea or land is not known; a sea pair with no route
  modelled; or no trade recorded (flows under 1,000 t and USD 1 million are not kept). The question
  is kept in the address (`rf=` in the hash), nothing in the browser's storage.
- **Typical ports (Atlas assumption)**. A pair is given a load and a discharge port per cargo family,
  role and coast (`pipeline/freight/ports.py`, with the rows of the modules of `pipeline/freight/gateways/`: `food.py`,
  `coasts.py` and `energy.py`, whose pages were read in November 2026, and `sourced.py`, `port_pages.py`,
  `us_districts.py` and `us_arrivals.py`, read in December 2026). Every row has a port, a freight zone, the cargo families, the role
  (load, discharge or both), a source id and the page read, and a note of what the page says. The
  first row of a family and role is the country's principal gateway. When a country has no row for
  the cargo, the loader falls back, in this order, to a row of the same family for the other role
  (never for oil and gas terminals), the port of the earlier table for that family, the country's
  general-cargo row or the port that a page calls the main one of the country (food, fertiliser, metals),
  the earlier table's port, and the searoute port nearest the country's label point. Each port is published with its basis, for the end
  that it serves: a port that loads some lanes of a cargo and receives others keeps the page and the basis of each, and the foreign port of a
  landlocked country has its own on the lane:
  - "page names the cargo" (a row whose page names this cargo at the port; it includes rows whose
    note records that the page does not give the direction or the period);
  - "page names the cargo in the other direction";
  - "page names the plant, not the cargo" (a row whose page names the steel works, the alumina refinery or another plant
    that the port serves, and not the cargo of the berth; the page gives no direction, so the row is one basis in both; the
    source link stays; the loading of refined products at the refinery towns of the EIA country briefs is of this kind, because a brief
    does not say which refinery exports: Pengerang, Port Dickson, Mumbai, Vadinar and Si Racha, whose note says the same: it loads
    33 pairs of Thailand's refined-products exports, 6.23 Mt in 2024);
  - "general port of the country" (a page calls the port the main one of the country, or its container and general cargo port, and
    names no cargo of the pair);
  - "port not known".
- **"Port not known"**. The last two steps of the fall-back rest on no page: a port of the earlier table that no page
  was read for, and a port that is only the nearest to the centre of the country. Since the twenty-third release the
  atlas does not name them. The engine still needs a point to draw the line to and to count the distance from, and it
  keeps the one it had; the end is published as "Port not known", under a code that starts with a question mark, with no
  source and no freight zone. The lane page, the Route finder and the route page say once that no page read names the
  port, the country page puts all such ends of a cargo in one row, and the validator refuses a port that has a name and
  no source. 416 of the 3,701 main lanes (3,653 seaborne, 48 mixed) have such an end.

  Share of 2024 pair-end tonnage as published in the pairs files (each seaborne pair counted at its
  two ends, 16,542 Mt; for each role, a port keeps the weakest basis of its own country's uses in the file, and
  that of its neighbours' only where its country has none; a transit port is one more port): page names the cargo 91.2%, general port of the country 4.5%, other direction 1.2%, page names the plant
  0.9%, port not known 1.2%, no port (not routed) 0.9%. Before the readings of December 2026 a page named the cargo for 67.3%, and
  24.7% rested on no page. Many rows cite a Wikipedia article; the others cite port authorities, operators, public agencies and the trade
  press. The ports of entry of crude oil and products into the United States come from the customs records ("The port of arrival of a United
  States import", below); the twenty smaller trades of which these hold too little (0.5 Mt), and the lanes kept for their history, have
  the port of the EIA company-level imports file (2024); the crude discharge
  ports of Indonesia, Malaysia, Japan, South Korea and India and the products load ports of
  Malaysia, India and Thailand are the refinery towns of the EIA country briefs (a refinery is the
  evidence; the brief names the refinery, not the berth); Taiwan's crude ports are the two named by
  its EIA brief; the Netherlands' crude ports come from the Wikipedia list of oil refineries. LNG
  rows are the terminals of the atlas's own layer (GIIGNL annual report); those of Brazil stand in the order of what they sent out
  in 2024, by the gas bulletin of the ministry.

  Each row of December 2026 was read twice: a second reader, who did not have the first answer, was given the page's text and said which cargoes
  the port loads or receives. A row was kept when the two agree. When the page names the cargo and no direction, the row serves the direction that
  was looked for, and the other one too when no other page answers it for the country; its note says so. A page that gives its terminal to one direction serves that one alone:
  the fertiliser terminal of Ruwais "is to suit the export of" urea and ammonia, and what the Emirates buy of them keeps the general port of the country. When the page names no cargo, the port is a general one
  only if the page calls it the main one of the country. A cargo for which no page was found has no row (the `UNSOURCED` table of `coasts.py` keeps the largest of them,
  that of `energy.py` the landlocked countries). The lane page and the Route finder say once,
  under the ports, "Port pages read in <month>" when at least one of the ports shown names a page. The month is the constant `PORTS_READ` of
  `pipeline/freight/ports.py`, written into the header of each lane file (`portsRead`); a row whose page was read in another month carries its own
  (`read` of the port in the lane file), and the line then names both months. The country pages do not carry it: their ports come from the profile
  files, which have no field for it.
- **The loading port of a United States export**. The Census Bureau and, for coal, the Energy Information Administration count the
  exports by customs district and by country of destination ("Ports of loading and discharge from official statistics", below). When the
  file has the destination of a lane, the lane loads at a port of the district with the largest share of the tonnes; when no district has
  half of them, the page gives the ports of the two largest, each with the share of its district, and the lane is drawn from the first (basis `measured`:
  188 lanes, 39 of them with two ports). Wheat for Japan loads at Kalama, 4,329 nm, and no longer at New Orleans, 9,228 nm. A district is not a port:
  the port of each district and cargo is typed in `pipeline/freight/gateways/us_districts.py` with the page that names it. It is the port of the
  district that ships most of the cargo, read twice like the other rows, and compared with the tonnages by port of the Army Corps of Engineers.
  Coal counted in the district of Seattle crosses the border by rail and loads at Roberts Bank, in British Columbia, and the page of the lane says that this port is in Canada; corn of the district of Los
  Angeles leaves in containers, from Long Beach in 2024 and mostly from Los Angeles, next to it, in 2023 and 2025. A destination that the file does not have, and
  crude oil, whose districts are known for all destinations together, keep the rules above.
- **The port of arrival of a United States import**. The Census Bureau counts the imports too, by country of origin, and by customs port ("Ports of loading and discharge from
  official statistics", A10). A trade by sea into the United States ends in the customs district that received the most of that cargo from that seller, at the customs port of the district
  that received the most; when no district has half of the tonnes, the atlas gives the ports of the two largest, each with the share of its district, and the voyage is drawn to the first
  (basis `measured` again: 166 lanes, 59 of them with two ports). A smaller trade ends in the same way when the Bureau recorded at least 100 tonnes of it by ship and a tenth of the tonnage that
  the atlas gives it: 405 pairs of 2024, 46.3 Mt, 119 of them with two ports (17 of the 405 have no route, because the atlas knows no port for the seller, landlocked in most cases). The Route finder names
  the first of the two ports of such a pair and gives the distance to it; the second counts in the passages that the trade may cross. The floor is an Atlas assumption
  (`FLOOR_T` and `FLOOR_PART` of `pipeline/freight/build_port_arrivals.py`): under it the districts are those of a few parcels and not of the trade. Of the 39 kt of refined products of
  Estonia, the Bureau has 0.1 kt.
  The statistic names the port itself, so that no page is needed to choose it, as one is for an export: `pipeline/freight/gateways/us_arrivals.py` only says which point of the map stands for each
  of the 64 customs ports. A customs port is an area that can hold several harbours, not a berth: Ponce is the south coast of Puerto Rico, which is a customs district of the United States (the Bureau
  counts the trade of the Virgin Islands with that of the country too). The point is the port of that name in the list of the route package, and Hampton Roads for Norfolk and Newport News.
  Where the harbour of the name is too shallow for the ships of a cargo, the point is a terminal with another name: Marcus Hook for the crude oil of Chester and Eddystone for its steel and its other
  cargoes, the Louisiana Offshore Oil Port for the crude oil of Morgan City, and Limetree Bay for the refined products of Christiansted, on Saint Croix. An oil terminal stands for its cargo alone: a
  new cargo at such a customs port stops the builder. Where that list has no such port, or puts it some kilometres away, the point comes from the Coast Pilot of the National
  Oceanic and Atmospheric Administration or from the dock records of the US Army Corps of Engineers: the head of the same file names these ports and quotes the pages. Gramercy, Lake Charles and
  Wilmington (North Carolina), which the list does not have, keep the points that the atlas had before. The
  statistic is the source of the port for that seller only: a pair for which it recorded nothing there keeps the source of the ordinary rules. Until 30 December 2026 every trade of a cargo ended at one port, whoever sold it: the crude oil of Iraq, of Brazil and of Guyana went to
  the Gulf coast, and more than half of each landed in California in 2024; that of the United Arab Emirates, a smaller trade, ended at Houston, and 99% of it landed at Richmond, in California.
  Three main lanes keep the port used before, because the Bureau recorded no arrival by ship from the seller in 2024 (aluminium of Malaysia, phosphoric acid of the Netherlands, pig
  iron of Indonesia): only the seller declared the trade, and the page says so. A smaller trade under the floor keeps the usual port of its cargo as well, and so do the trades of the fifteen cargo
  groups that have no lane into the United States, for which the file was not read (110 pairs, 2.0 Mt: ferrous scrap, soybeans, wheat and corn among them): the Route finder says of each pair
  with no lane whether its port is that of its customs records, the usual port of the cargo, one where a page names the cargo in the other direction or a general port, or that no page names it. A lane that is drawn only for the years of its history keeps the usual port too: the file is of 2024, when such a trade had stopped or nearly so (43 of the 46
  were at about a twentieth of their best year or less), and says nothing of the years when it was large; where the file has districts of the seller and the lane has a choice of ports, its page says of which year they are. The page of a lane of this kind that names a port says that its ports are those of the trades of 2024, and that the cargo may have used another one in the years of the lane: Russian ammonia went through foreign ports until the terminal of Ust-Luga began to load, and the fertilisers of Belarus through Klaipeda until February 2022. What the seller still shipped in 2024 is a pair like any other. The other end of a
  lane whose ports are measured lists the ports of its options too, each with its source: the coffee of Colombia loads at Buenaventura, with Cartagena as the option.
- **Coast rules** (`COAST_RULES`, Atlas assumptions with their reason) choose a gateway from the
  other end of the pair: Russia by destination basin (Far East for East Asia, Black Sea for the
  Mediterranean, Baltic otherwise; crude for India may load on the Baltic or the Black Sea); Saudi
  crude loads at Ras Tanura, with Yanbu on the Red Sea as an option only for the buyers it reaches
  westbound through the Red Sea (from the EIA brief on Saudi Arabia: a record 18% of seaborne
  crude exports loaded at Yanbu in the second quarter of 2024; in the 2024 pairs 57.5 Mt of Saudi
  seaborne crude, 18.6%, is on the westbound side and 251.7 Mt on the other); Malaysian crude for China loads at the anchorage off Johor, where tankers pass
  their cargo from ship to ship (a press article names the place; customs count far more of this oil in China than Malaysia produces); refined
  products between Egypt and Saudi Arabia stay on the Red Sea (Ain Sokhna on the Egyptian side; Yanbu for what Saudi Arabia ships and Jeddah for what it receives), and
  the crude of the Gulf for Egypt lands at Ain Sokhna, the head of the pipeline to the Mediterranean; the other refined products that
  Egypt buys land at Alexandria when they come from west of Suez and at Ain Sokhna when they come from the Gulf, the Red Sea or Asia, a page naming each port;
  those that the Gulf states send to Saudi Arabia land at Ras Tanura, on their own sea, with Jeddah as the option (the page names both ports and no origin);
  alumina from Ireland for Russia lands at Saint Petersburg, which a press page names for it, and the rest at Vanino, on the Pacific; iron ore of the United
  States leaves from Duluth-Superior, on the Great Lakes, and from Long Beach for Asia, where the ore of Utah is loaded; Colombian coal and Brazilian iron ore for Mexico land at Lazaro
  Cardenas, on the Pacific, the port that the pages read name for them; Guatemala, Colombia, Mexican crude oil and Russian fertilisers follow the pages described after this list;
  South-East Asian coal into South China; Canada by ocean (Pacific gateways for Asia, Oceania and
  the Pacific coast of the Americas, St Lawrence and Atlantic otherwise); Saudi dry-cargo imports
  (Red Sea from west of Suez, the Gulf otherwise); Mexico, Colombia and the five countries of the
  Central American isthmus by the ocean of the other end (two of these countries that trade together take their Atlantic side, and where a page names a port of one of them, the other takes its own port on
  that ocean: the sugar of Puerto Quetzal lands at Buenaventura and crosses no canal); France by basin of the other end (the
  Mediterranean and the Black Sea take Fos, the countries of the Atlantic, the North Sea, the Baltic and
  the Americas take the Channel and Atlantic ports named by pages, Rouen and La Pallice for grain, Montoir
  for ammonia and soya meal, and Le Havre as the general port; Asia, the Gulf, East Africa and Oceania take the
  grain ports of Rouen and La Pallice and Fos for the other cargoes; six rules, for the grain exports by port (`fra-grain-ports`: see the
  grain paragraph of the new groups below), for the other grain flows, for the oils and fertilisers, for general cargo, for the refined products shipped,
  from Lavera to the Mediterranean and the Black Sea and from Le Havre to the others, and for the alumina landed, at Fos and at Dunkirk in the same way);
  Spain for the refined products landed (Bilbao for the countries of the Atlantic, the North Sea, the Baltic and the Americas, Barcelona for the others,
  the two ports of the port statistics); Turkey for scrap, pig iron and direct-reduced iron
  (Karadeniz Eregli for the partners of the Black Sea, Iskenderun and Izmir, the general port of the country on the Aegean, for the others, the page naming the
  steel works and not where scrap lands: Iskenderun is the principal port and Izmir the option of every pair of the Mediterranean basin, so that the lane
  page says that no source gives the split; both rows serve the two directions, since the page gives none, so that Turkish exports of the
  three groups to the Mediterranean load at Iskenderun and, since the sixth release, no longer at Izmir alone: 14 pairs). A rule that needs a product distinction
  that customs data do not make is not written (HS codes do not separate coking from thermal coal).
  Where a page gives the tonnage of a cargo at the ports of two coasts, and neither where it comes from nor where it goes, the port with the most is drawn for every partner, and a port of the
  other coast is an option of the partners whose ships meet that coast first (`also` of a rule; `BY_SUEZ` of `port_pages.py` lists the countries of the Indian Ocean whose ships reach the
  Americas by Suez or round the Cape of Good Hope), so that the canal is a passage that the cargo may cross. Such are:
  - *Guatemala*, by its port statistics of 2025. Puerto Quetzal, on the Pacific, lands 72% of the fuel that the country buys, 90% of the coal, 78% of the corn and 81% of the fertilisers, and loads
    93% of the sugar that it sells; the rest is at Santo Tomas de Castilla and Puerto Barrios, on the Caribbean, and rice is named at both coasts. All the wheat, the soybean meal and the steel land at
    Puerto Quetzal, and soybean oil and sulphur are named there alone: cargo from the Gulf of Mexico has to cross the canal. From Argentina the shortest way is through the Strait of Magellan,
    6,301 nm against 6,556 by the canal, so these voyages are drawn there; no page read says which way the ships take, and the atlas counts a way of similar length as a choice for the straits
    of Asia only (below). All the nickel ore and the palm oil leave from Santo Tomas de Castilla, and the crude oil from the terminal at the end of its pipeline there. No page names the port where
    Panama lands the nickel ore (0.09 Mt in 2024): it is "Port not known", and the voyage is drawn to the coast where the ore is loaded, on the Caribbean.
  - *Colombia*. Its sugar loads at Buenaventura, on the Pacific, for every buyer: the statistics of the port companies name it among the main cargoes of that port alone, and a press page gives it 93% of the
    country's sugar from January to November 2025. Its coffee loads there too (72% by the same page), with Cartagena, on the Caribbean, as the option. Of the corn, the soybeans and the soybean meal
    that it buys, about 30% land at Buenaventura, by the president of the poultry growers' association, who does not say from whom: an option of the sellers on the Atlantic side, which are drawn to the Caribbean.
  - *Mexican crude oil* loads at Dos Bocas, on the Gulf, and at Salina Cruz, on the Pacific, for the west coast of the Americas: press pages name Salina Cruz for a cargo to Washington, in 2014, and
    for one that left on 27 October 2016 and was unloaded at Martinez, in California (Argus Media, 15 November 2016). For Asia the pages name both coasts: 68,700 barrels a day left Salina Cruz for the Far East in February 2024, a rate that would give about a quarter of what China, Japan, South Korea and Taiwan bought in the year. So these
    four trades keep the port of the Gulf first, and Salina Cruz is the option.
  - *Russian fertilisers* load at Saint Petersburg and Ust-Luga, on the Baltic, and at Novorossiysk and Tuapse, on the Black Sea. The ports of the Black Sea and of the Sea of Azov ship about 3.4 Mt of them a year, 8.5% of the
    exports (Expert, 24 April 2025); a table of freight rates of 4 July 2024 has Tuapse for the urea of Constanta, in Romania, and of Iskenderun, in Turkey (ISM Report), and no page gives the tonnage by buyer. For the buyers on
    the Black Sea, and for Turkey, the voyage is drawn from Tuapse, on the same sea, which is an assumption for the DAP and the ammonium nitrate; the others keep Ust-Luga first, with Novorossiysk and Saint Petersburg as options
    (Saint Petersburg moved 15 Mt in the first nine months of 2024, and Ust-Luga 12.4: Morskie Vesti Rossii, 2 December 2024). Taman, on the Black Sea too, is not one of them: its terminal shipped its first iron ore in July 2025
    (Kommersant, 12 August 2025) and its first fertilisers in September (1520 International, 10 September 2025), and the trades drawn end in 2024. For the same reason it is no longer an option of the iron ore that China buys. *Sulphur* for the same buyers is drawn from Port Kavkaz, on the Kerch Strait, which
    that table of freight rates has for Turkey, with Ust-Luga as the option; Taman, 25 km to the south, loads the sulphur of Kazakhstan (Argus, September 2025). The *nitrogen solutions* load at Saint Petersburg, the principal port, and at Novorossiysk, drawn for the buyers on the Black Sea and for Turkey: the pages name each for cargoes to the United
    States, of 2022 and 2023. *Ammonia* keeps Ust-Luga for every buyer: the terminal there has loaded since May 2023, first for Europe and Turkey (Argus Ammonia Analytics, 13 July 2023), Turkish
    buyers are among the regular outlets of Russian ammonia (Hellenic Shipping News, 24 December 2024), and the terminal of Taman was still to open in 2026 (Interfax, 27 April 2026). *Iron ore* leaves Novorossiysk (3.57 Mt in
    2024), Saint Petersburg (2.08 Mt), Ust-Luga (1.27 Mt) and Nakhodka (1 Mt), and the page does not say for whom (Kommersant, 12 August 2025): Novorossiysk is drawn, and Saint Petersburg for the buyers on the Baltic.

  A page names a port for a cargo and seldom for a partner, so in the twenty-third release the route of every pair of 0.4 Mt and more was compared with the
  shortest one between two known ports of the same two countries, and those at least 1.6 times as long were read one by one: a pair that a page's port would have
  sent round a continent takes the port that another page names on the partner's side (the crude of Canada for Europe from Whiffen Head, in Newfoundland, and not
  from Vancouver; coal for Canada at Belledune).

  A page also has a year, and the trades drawn are those of 2024. The rows were read once more for that on 30 December 2026, and these changed:
  - the manganese ore of South Africa loads at Port Elizabeth (8.35 Mt in 2020/21 against 2.92 at Ngqura, by the figures of Transnet that the minister gave to Parliament), with Saldanha Bay and Ngqura as options.
    The page of Ngqura speaks of a terminal to come. Saldanha Bay lies on the Atlantic and the two others on the Indian Ocean: the rule that lists no port of another ocean does not hold for South Africa,
    where nothing lies between the two (`ONE_COAST` of `ports.py`);
  - the iron ore of India loads at Paradip, with Dhamra and Mormugao as options. The ministry's report has 15.4 Mt of ore and pellets moved overseas there in 2024-25, the two directions together, against 10.6 Mt
    for Dhamra and Gopalpur together; the page of Dhamra, which came first, speaks of exports to come;
  - the LNG of Brazil lands at Salvador, with Santos and Vila do Conde as options: the terminal of Pecem has received nothing since the end of 2023;
  - the refined products that Ukraine buys by sea land at Izmail, on the Danube, since tankers were not allowed into its sea ports in 2024 (CFTS, 16 September 2024); those of Lithuania come by rail and by road;
  - the zinc ore that Canada buys on the Pacific lands at Vancouver, and the LNG that it buys lands at Saint John whatever the ocean of the seller, its only import terminal in the report of GIIGNL;
  - a page of another time names no port any more, and the end is "Port not known": Churchill, which loaded its first zinc ore in over twenty years in August 2024; Ras Lanuf for the refined products of Libya, whose
    refinery has not run since 2013; Weda Bay and Morowali for the nickel ore that Indonesia sold, since their pages have it coming in. The coke of Russia for Turkey and India is drawn from Novorossiysk, the general
    port of that coast: Taman handled only coal and sulphur in November 2024 (Kommersant).
- **Coast options**. Where neither a single gateway nor a rule decides, a pair keeps up to three
  options per end. The main option is the principal gateway, not the shortest route ("nearest
  coast" would send Canadian wheat for Europe through Hudson Bay); the others are
  listed with their distances, with no weight (the ports of the United States, above, are the exception: their shares are measured, where a cargo loads and where it lands). When a coast rule chose the principal port of such a lane, the lane page says so in the same sentence (`portRule` in the lane file: 202 lanes). No other measured split is loaded (`pipeline/freight/splits/` is empty). Freight zones: 40, in
  `data/freight/zones.json`.
- **Geometry**: shortest sea path on Eurostat's SeaRoute maritime network, using the `searoute`
  package (version pinned in `pipeline/requirements-lock.txt`; the build records the version and the date of its
  changelog in the registry). The package's changelog dates version 1.6.0 "15/03/2026" (the line is read from the
  installed package by `pipeline/freight/routing_edition.py`, never typed); the package states no date for the network
  itself, and credits Eurostat's SeaRoute Java library for it. The year printed with a distance is therefore the date of
  that changelog line, a statement about the edition and not about when the sea was surveyed. The package's README
  says: "Not for routing purposes! This library was developed to generate realistic-looking sea routes for
  visualizations of maritime routes, not for mariners to route their ships." The atlas draws the consequence that its
  distances and laden days are schematic and are not a transit time (the About window says "Not for navigation"); keeping
  them and the laden days computed from them, in spite of that sentence, is a choice made without the owner, listed in `PROGRESS.md`. Port coordinates come from the UN/LOCODE list bundled with the
  package, with terminals added by hand from their pages. Always avoided: the Northwest Passage,
  and the network's lane along 50 S that no cargo ship uses between South America and Asia (every
  edge with a point south of 42 S between 55 W and 140 E). Two passages are closed to every route:
  the Johor Strait, blocked by the Johor–Singapore Causeway, and the Kanmon Strait between Honshu
  and Kyushu (fairway 12 m deep in 2016, Japanese Wikipedia; too shallow for the bulk carriers and
  tankers the atlas routes).
- **River legs** (`pipeline/freight/river_legs.py`). The sea network ends on the coast, and a port far up a
  river has no node near it: Rouen is 53 km from the network, and snapped to a node on the coast near Dieppe, every lane from
  Rouen would start at sea and leave the Seine out of its distance (barley from France to the Netherlands would read
  196 nm, less than Le Havre to Rotterdam, 246 nm). A port of the table `RIVER_LEGS` (port, river, the node of the
  network at the river's mouth, the length of the leg in km, the page and its sentence) is routed from that node, and the leg
  is added to the distance of the main route and of every alternative and parallel option (`routing.route()`, which every
  plan goes through, so the days follow). The drawn line starts at the port's own point and runs to the mouth in one straight
  segment, not along the river; the lane, route and Route finder pages say so, with the page. Rouen: French Wikipedia, Port
  de Rouen, "L'activité portuaire se répartit tout au long de la Seine entre Rouen et Honfleur sur environ 120 km", read on
  24 November 2026: 120 km, 65 nm; the mouth is the node of the network nearest to Honfleur, which is 8 to 10 nm up the
  estuary from the node of Le Havre, so a route from Rouen is longer than the same route from Le Havre by the leg and that
  stretch. The same page gives another figure, "à 80 km de l'estuaire par le fleuve et à 6 heures de navigation": the 80 km are
  to the estuary, the 120 km are to Honfleur, at the far end of the estuary, where the network's node is; the leg is the 120 km,
  and the days of a lane count it at the lane's speed. Bremen, since the sixth release: 55 km from the network, it is the other
  port of an open choice of German lanes and never the principal port of a pair. No page read gives the length of the Weser between Bremen
  and Bremerhaven: the English Wikipedia page of the river, read on 24 November 2026, says "It passes through the Hanseatic city of Bremen.
  Its mouth is 50 km (31 mi) further north opposite the ports of Bremerhaven and Nordenham", a distance to the north that is shorter than
  the straight line between Bremen and the node of Bremerhaven, the one the router already used for Bremen (56.5 km), so it cannot be the
  length by river between these two points. The leg is that straight line, 56.5 km, 30 nm: an Atlas measure, the segment the map draws,
  and shorter than the river (the row says `"measure": "straight"`; a test recomputes it from the two points and requires every leg to
  be at least as long as the straight line between its ends). The twenty-third release added seven ports with such a straight leg, whose pages give no length by water either: Sunndalsora (65 km, from Kristiansund), Porto Trombetas (643 km, from Macapa), Port-Alfred (109 km, from the Saint Lawrence), Puerto Ordaz and Palua (238 km, from the Boca Grande), Convent and Gramercy (79 and 63 km, from New Orleans). Stockton, a port of arrival of the United States, has one too (66 km, from Suisun Bay on the San Joaquin), and so has Narvik (204 km, down the Ofotfjord and the Vestfjord to the sea off Bodo): the node nearest to it is on the straits north of Harstad, and from there the router went round the Lofoten islands by the north, 128 nm more to Rotterdam. Port Kavkaz has one too (44 km, down the Kerch Strait to the Black Sea): the node nearest to it is in the Sea of Azov. So has Izmail (171 km, down the Danube to the Black Sea): the node nearest to it is the port of Constanta, where a voyage to Izmail ended. The caches of routes (`route_cache.json`, `geom_cache.json`) are keyed by the table. A test
  (`test_ports.py`) requires a leg for every port of a flow's gateway that is more than 50 km from the coast and the
  network, the terminals at sea that are typed by hand apart;
  the other ports of the tables at 20 to 50 km from the network (estuary and river ports, and islands) are listed in
  `test_fnce.py`, which reads the port tables and fails when a port at that distance that is not on its list comes into one, and are not changed.
- **Passages crossed** are found geometrically. A gate is a short line drawn across a strait,
  canal or cape, both ends on land: 20 gates (`GATES`), the two capes as meridians 0.03 degree off
  20 E and 69 W so that no network node lies on them ("Cape Horn" includes the Strait of
  Magellan). A route crosses a gate when one of its segments intersects it under a half-open
  orientation test and the number of crossings is odd (a route that touches the line and turns back
  has not passed); longitudes are normalised, so crossings after the antimeridian are seen. The same
  gates forbid a passage when a route must avoid it.
- **Cape Horn rule**: a route may use Cape Horn or the Strait of Magellan unless one of its ports is
  on the Indian Ocean or Asian side: east of 20 E, outside the Mediterranean, the Black Sea and the
  Baltic (north of 30 N and west of 45 E), and not in the South Pacific (south of the equator and
  east of 140 E: eastern Australia, New Zealand, the Pacific islands may use the Horn). South
  Atlantic cargo for Asia therefore goes round the Cape of Good Hope. An alternative through the
  gate is named "Magellan Strait" or "Cape Horn" by where it crosses.
- **Canal limits**: classes that cannot transit laden are routed around the canal.
  - Panama: VLCC, Suezmax, Capesize, Newcastlemax and VLOC. Neopanamax locks allow 51.25 m beam
    and 15.24 m draft.
  - Suez: VLCC and VLOC. Draft is limited to 20.1 m.
- **Draught rule for straits** (`vessel_rules.py`): a class avoids a strait only when its laden
  draught, read on a cited page, exceeds the strait's limit, read on a cited page. Limits: Malacca
  and Singapore 20.5 m (the Malaccamax draught, the figure also quoted on the Malacca page of the
  atlas), Sunda 20.0 m (a minimum depth, used with no under-keel margin), Torres 12.2 m (ships of
  12.2 m static draught or less may transit). Draughts: VLOC 22.0 m (Valemax, lower figure of
  22 to 23 m loaded), Capesize 18.0 m, Handysize 10.0 m (Wikipedia, read in November 2026). So a VLOC
  avoids Malacca, Singapore, Sunda and Torres, and a Capesize avoids Torres. A class without a
  sourced draught is not restricted: Panamax and LNG carriers (their pages give a canal's maximum
  draft or the draft of the largest ships, not a laden draught of the class), Newcastlemax,
  Kamsarmax, Supramax, Ultramax, VLCC, Suezmax, Aframax, LR2, LR1, MR, handy tankers, VLGCs and
  container ships (no page figure). The list is repeated in `QA.md`.
- **Carrier practice**: Capesize, Newcastlemax, VLOC and VLCC voyages use the Cape of Good Hope
  instead of Suez when the Cape costs four extra days or fewer, because of canal tolls and draft
  limits. Suez is then shown as the shorter alternative.
- **Main route** = the shortest route under these rules for the lane's primary class.
- **Passages a cargo has to cross, and passages it may cross.** Customs data do not say which of
  two near-equal passages a ship took. Two groups of passages are treated as substitutes: Sunda,
  Malacca and Singapore, and Lombok and Makassar between the Indian Ocean and the South China Sea
  or the Pacific; and the Taiwan Strait and the Luzon Strait. For each group that the main route
  touches, the best route through each member is computed, and for each vessel class of the lane
  the members it may use under the draught rule and within 5% or 300 nm of its best one are kept
  (`PARALLEL_PCT`, `PARALLEL_NM`). A passage that every kept option crosses is one the cargo **has
  to cross** (`via`); otherwise the members are passages of which the cargo **may use one**
  (`viaAlt`, shown as "One of"). The same holds for coast options: a passage that only some port
  options cross goes to `viaAlt` ("May also cross"). The Korea Strait is also tested against the
  best route around it under the same limits (`ROUTE_AROUND`): from the Pacific to the Yellow Sea, a
  route south of Japan through the Osumi Strait is up to 4.7% longer (Vancouver to Qingdao, 5,177 and 5,422 nm) than the
  network's route by the
  Tsugaru Strait and the Sea of Japan, so such cargo may cross it. "Has to cross" therefore means:
  no route of similar length (5% or 300 nm, per class, under the same limits) avoids the passage,
  among the parallel members, the port options and, for the Korea Strait, the route around it.
  Elsewhere the main route's passages are certain. Where no tonnage has to cross a passage (the "at
  least" figure rounds to nothing at the precision printed), the pages say so in words ("no cargo has
  to cross it", "none has to cross, up to 12% may") rather than print "at least 0". Applied to every passage, the same test would
  turn most of the "at least" tonnage of Lombok, Makassar and Ombai, and part of Dover's and
  Singapore's, into "may cross", through ways round the network offers (the Alas Strait, the
  Banda Sea, north of Scotland, the Durian Strait) that are not how these ships sail, against
  PortWatch's 950 and 1,085 Mt of dry cargo at Lombok and Makassar in 2024; the measurements are in
  the comment of `ROUTE_AROUND`, and `routing.classify(..., around=GATES)` gives that reading. The
  chokepoint pages name the routes of similar length that the atlas does not count as a choice
  (`parallelNote`). `QA.md` also prints
  the "at least" and "up to" tonnage of Malacca, Sunda, Lombok, the Taiwan Strait and Luzon at 3% or
  150 nm, 5% or 300 nm and 10% or 500 nm, recomputed from the cached option distances; the table
  says "Incomplete" and gives the tonnage left out when some pairs could not be recomputed.
- **A pair of the United States counts by coast.** A lane into or out of the United States is drawn to a port of the district that has half of the trade, or to the ports of the two
  largest (above); the rest can load or land on the other coast. In the tonnage of the passages such a pair is cut by the coast of its customs districts: Alaska, Washington, Oregon,
  California and Hawaii on one side; the Atlantic coast, the Gulf, the Great Lakes and the Caribbean on the other. Every district counts, those too that the two district files put together in
  their last row (`pacific` in section 3, "Ports of loading and discharge from official statistics"). The shares are those of the latest district files: after a new customs year they stay
  those of the year before, on the new tonnes, until a person loads the new files, and the page of a lane gives their year. Each coast counts for its share of the tonnes and for the passages of its own
  ways: those to the ports of the lane on that coast or, where the lane has none there, those to two ports of the coast, New York and Houston or Los Angeles and Seattle (`COAST_PORTS` of
  `pipeline/freight/build_lanes.py`, an Atlas assumption). Of the two ways, a passage that both cross has to be crossed, and one that a single way crosses may be. Canada, Mexico, Colombia and
  the countries of Central America with a seaboard on each ocean have, in the atlas, the port of the larger part of their trade. Where no page read gives them a port on the other ocean
  for the cargo, the smaller part may cross the Panama Canal and does not count in "at least" (`partnerCoast` of the lane file: the page of the lane says why under its table, for the coffee of Honduras and of
  Costa Rica among others). A port that a rule gives for the cargo whatever the partner (the sugar of Colombia, above) is no such case: every part of the trade loads there. The crude oil that Mexico sells to California loads at Salina Cruz, on the Pacific, and
  crosses no canal. A coast with less than 0.5% of the trade is left out (`COAST_MIN`). The pairs file writes the cut in `coasts` when the coasts do not cross the same
  passages: 330 pairs of 2024. Of the crude oil that Brazil sold to the United States, 87% has to go round Cape Horn, and of Nigeria's 2%. The page of a lane keeps the passages of the voyage that it names and draws, from
  the main port to the main port, and gives, in a table under them, each passage that the whole trade does not cross as that voyage does, with the share of the trade that has to cross it and the share
  that may, then the share of each coast (`coasts` of the lane file, the parts of the pairs file with the name of their coast; `web/src/lib/coasts.ts`). Where another port of the lane changes the
  passages, `via` and `viaAlt` are those of every port, as in the pairs file, and `drawn` has those of that voyage (607 lanes of 2024): steel from Japan for the United States is drawn to New Orleans
  through the Panama Canal, and the 36% of it that landed on the Pacific side does not cross it. A lane with no `coasts` (556 of them) has no such table: its page says under the voyage what those to
  the other ports cross (`via` and `viaAlt` of each row of `opts`). Colombian coal for Guatemala is drawn to Puerto Quetzal through the canal, and to Santo Tomas de Castilla it has to cross none; crude
  oil of the United Arab Emirates for South Korea is drawn from Fujairah, and from Das Island it has to cross the Strait of Hormuz; Russian fertilisers for Romania are drawn from Tuapse, inside the
  Black Sea, and from Ust-Luga they have to cross the Danish Straits. So the page names every passage that the lane may cross, and whose voyage crosses it. On the page of a passage that only some of these voyages cross, the trade counts as "may cross", unless it moves
  both by sea and overland or has no tonnes in the year of the file. The Route finder and the map read the same fields.
- **A cargo that crosses land between two ships.** For a Suezmax, the first class of the lane, the network goes round Cape Horn from Guyana to California. No page read shows that crude oil going
  that way: a large part of it crosses Panama by pipeline, between two ships, from Chiriqui Grande on the Caribbean coast to Charco Azul on the Pacific coast. The lane is drawn as these two
  voyages; its distance and its days are their sum, the Panama Canal is a passage that the cargo may cross, and the page says so in one sentence with three dated pages (`RELAYS` and
  `PANAMA_WAY` of `build_lanes.py`). That the whole lane goes that way is an Atlas assumption: no page gives the part of each way. The part of Colombia's crude that lands on the Pacific coast
  counts in the same way; its lane ends in Texas, and its page says it of that part with the two pages that name it (`PANAMA_PART`).
- **Alternatives**: when the main route passes Suez or Bab el-Mandeb, the alternative avoids Suez,
  Bab el-Mandeb and Panama (so that "avoiding Suez" never goes through Panama). When it passes
  Panama, the alternative avoids Panama; when that one goes through Suez, a second one avoids Suez
  and Bab el-Mandeb too, labelled by the cape it rounds. Each carries its distance and extra laden
  days, and a Red Sea alternative carries the Red Sea status note. That note, "Drawn on the normal routing", stands on a lane only where the voyage drawn crosses the Suez Canal or Bab el-Mandeb. Where it
  crosses neither and the voyage to or from another port of the lane crosses one of them, the note says this instead (`ELSEWHERE` of `build_lanes.py`, 21 lanes: Saudi crude oil for the Netherlands is drawn from
  Ras Tanura round the Cape of Good Hope, and from Yanbu it goes through the Red Sea). An alternative more than 3.0
  times as long as the main route is not shown; the lane then says "No practical sea alternative", "between the main ports" where it has `drawn`.
  A route through Hormuz has no sea alternative and none is invented.
- **Caches.** `pipeline/cache/route_cache.json` (every routed pair, no geometry) and
  `geom_cache.json` (lanes and routes with geometry) carry a version key computed from the gates,
  the parallel groups, the draught tables, the speeds, the rule constants, the routing code and the
  `searoute` release: a cache built under other rules is discarded at load. A cold build of the
  lanes takes about 15 minutes (943 s and 921 s measured in November 2026), a warm one under a minute.
- **Laden days** are distance ÷ typical laden speed for the class (`SPEED` in
  `pipeline/freight/vessel_rules.py`): 11 kn for Capesize, Newcastlemax and VLOC; 12 kn for
  Panamax, Kamsarmax, Supramax and Ultramax; 11.5 kn for Handysize; 12.5 kn for VLCC, MR and
  handy tankers; 13 kn for Suezmax, Aframax, LR1 and LR2; 15.5 kn for VLGCs; 17 kn for LNG carriers and
  container ships; and 12 kn for a class that has no entry of its own, which is the default of `speed()` and today the
  chemical tanker and the mid-size gas carrier (their 12 kn is the atlas's default, not a speed chosen for the class). These
  are Atlas assumptions, published with each class (`vessel-classes.json`, source id `atlas`). The year printed beside the days (`at 12 kn · Atlas
  assumption · <year>`) is the year the speed table was set (`speed.y` of the class), an Atlas assumption: it is not the year of
  a measurement, and the route page's tile and the lane page's tile read it from the same field.

  **Dating of figures.** A figure the atlas computes wears one of four labels, and the year beside it is the year of the newest
  thing it rests on:
  - *Atlas estimate*: computed from sources and rules (shares, tonne-miles, a tonnage from a declared value, a distance and its
    days). The year is that of the newest input: the customs year of the tonnage; for a distance, the year of the release of the
    SeaRoute edition, written `SeaRoute <version> · <year>` and read from the registry (section 3, "Geometry"). That year is the
    date of the package's changelog for the version used. It does not say when the sea was surveyed.
  - *Atlas assumption*: a value the atlas chose (the laden speed of a class, the typical port, the typical class). The year is the
    year it was set.
  - *Atlas convention*: a bound the atlas set, so that bands neither overlap nor leave a gap, or because no page read gives it. The year is the year it was set.
  - *read YYYY*: a page that carries no date of its own, read in that year; the year is always said to be the year read.

  The year of a figure is, by kind: the customs year, the marketing year, a quarter (`2Q26`), a span of days ("28 days to" a
  date), the year of an edition, or "read YYYY". A distance whose edition has no release date prints `year not stated`, and
  `validate-freight.mjs` refuses the registry that lacks it. The CSV of the lane table of a commodity page names the edition
  in its `distance_source` column (the network, the version of the package and the date of its changelog, read from the
  registry) and, for a row that has a distance, ends its `licence` cell with the registry's own text for the network, which says
  its terms are to be confirmed; the file is offered or not by the sources of the tonnage, as before. A list of distances that has
  no tile of its own ends with one line, `Distances: Atlas estimate · SeaRoute <version> · <year>`, read from the same registry
  entry: the lane table, the "Routes served" of a vessel class page, the port options and the routes of a lane page and the
  "In the Route finder" paragraph of a route page. The closing line of the Route finder names the distances (the edition) and the days
  (the speed of the class, an Atlas assumption, and the year it was set) each with its own year. The distances of the country pages'
  partner tables and of the passage pages' detours are not named this way: they carry the credit line of their block.
  The closing line of the page of a route without a Baltic definition names its source with a year: the customs year of the corridor its ports,
  class and distance were chosen from (or the last year of its history), and for the two routes of the atlas that have neither, the routing
  edition the distance rests on (`distance on SeaRoute <version>`, with its year). The route sourced from a news item carries the date that
  page gives as its own, in the field `pageDate` of `routes_def.json` (never the date of an event its notes tell), which a test compares
  with the page's quoted date.
  On a vessel class page the size band, the typical size and the standard vessel of a class each print a year, or, where their page
  carries no date of its own (a Wikipedia article, a service page of the Baltic Exchange), `read YYYY`, and the source line under the
  band and the standard vessel says the month ("read November 2026"). The Baltic's Guide to Market Benchmarks, a page that states its own
  date (the ship manager's page says "Updated 22. Feb 2024": its figures print 2024), a version of an article ("version of 2025 read
  in November 2026" keeps 2025) and an Atlas convention keep their year (section 4).
- **Generated corridors** (`pipeline/freight/generated_routes.py`, called by `build_freight.py`). The 133 hand-written
  routes name 43.6% of the 8,271 Mt of 2024 seaborne tonnes of the 71 customs groups. For the rest, the pairs table
  is grouped, for each group, into corridors: the freight zone of the typical loading port and the zone of the typical
  discharge port of each routed seaborne pair (a port with no zone in the pairs file takes the zone of the nearest port
  that has one, the same country first: only the name of a corridor depends on it). The corridors that no hand-written
  corridor names are ranked by the tonnes outside the hand-written corridors, and the largest become routes until the
  group reaches the target of 70% of its seaborne tonnes (hand-written routes counted), or has 12 generated routes. A
  corridor needs at least 0.5 Mt and 2% of its group outside the hand-written corridors, and at least half of its own
  tonnes outside them. What the zone-to-zone corridors leave out is grouped again with the importing zones merged into
  regions (Europe, East Asia, and so on: an Atlas grouping listed in the code). Unrouted pairs (no gateway, no sea
  route) are in no corridor, and neither is a pair that carries a caveat of the kind `landlocked-centre` (a declared destination or origin that is a landlocked
  trading centre: Qatar → Switzerland sulphur makes no corridor and no route "Sulphur: Qatar to Switzerland"; the next sulphur corridor, from the
  US Gulf to the east coast of South America, takes its place in the 20 routes of the fertilisers and sulphur). The cap on the whole atlas is 120 generated routes for the groups of the first batch, which the routes of the last release may exceed (a published route stays, see below): the map draws every route, and a larger
  number made the world view unreadable even with the generated lines drawn thinner (about 120 more lines on top of the
  hand-written ones, 133 in November 2026). When the lists exceed it, the first corridor of each group that the audit's entries on named routes name is
  kept first (crude oil, iron ore, coal, refined products, LNG, steel, manganese, alumina, sugar, rice, rapeseed,
  coffee, cocoa, cotton, phosphate rock, DAP, urea, soybean meal, palm oil, corn, wheat, potash, soybeans), then the
  corridors are taken by their tonnes across groups, each group's in its own order, so that no corridor is left out
  for a smaller one of another group (before this rule, the first corridor of every group came first, and three
  corridors of 1.1 to 1.5 Mt gave way to corridors of 0.5 Mt of the minor metals). The groups added after this rule was
  set have a cap of routes of their own for each batch of groups added together, their first corridors first, so that no earlier route is dropped
  when a group is added (`LATER_GROUPS`; a group above 10 Mt of seaborne trade keeps its two largest corridors before the rest of the
  batch's cap is shared by tonnes, so that the tonnes alone cannot give one group ten routes and another one; of the 20 routes that the ten
  groups of fertilisers and sulphur share, sulphur has eight and ammonia two): 20 routes for the fertilisers and sulphur, 10
  for the eight groups
  of grains, oilseeds and pulses, 10 for the nine groups of metal bulks (ferrous scrap, chromium
  ore, pig iron, direct-reduced iron, coke and four ferro-alloys), and 6 for ammonium nitrate with limestone and the two-nutrient compounds. The result for 2024 is 167
  generated routes (122, 20, 10, 10 and 5) over 71 groups beside 133 hand-written ones (300 routes), and 64.7% of the seaborne tonnes named (all
  groups; 43.6% by the hand-written routes alone): ten of the 71 groups reach 70% (iron
  ore, coal, crude oil, corn, soybeans, bauxite, chromium ore, ferro-nickel, nickel ore and spodumene); the others stay short of
  it, among them LPG (66.4%: the two corridors that would take it past 70%, within the Mediterranean and from western Canada to Japan and Korea, have no place
  left under the cap, see the LPG paragraph of section 1),
  steel (43%) and refined products (52%), whose trade is spread over thousands of small pairs, and the
  groups whose corridors are all smaller than those kept (aluminium, refined copper, zinc concentrate, soybean oil, the minor
  metals: no generated route). `pipeline/freight/QA_routes.md`, written at each build, gives each
  group with its coverage, its reason when it is under the target, and the corridors the cap left out.
  **A generated route of the last release stays while its corridor exists.** The ids of the generated routes of the last release are in
  `pipeline/freight/released_ids.json`, written at each release by `pipeline/freight/release_ids.py` from the published `routes.json` (`docs/UPDATING.md`).
  A route of that list is generated again, whatever the caps and the other floors (the share of the group's tonnes, the share of the corridor that no
  hand-written route names, the target), as long as the routed seaborne pairs between its two ends (the zone of the loading ports, and the zone or region of the discharge
  ports) still add up to the floor of 0.5 Mt (`FLOOR_MT`); its pairs are taken first, so no new corridor shares one. The caps count these routes and the new
  corridors take the places that are left under them: a cap never puts a published route out, and a new corridor enters only while a cap is not full. A route
  whose corridor no longer exists is listed with its reason in `QA_routes.md` and leaves the atlas; when that is because the ports of its largest pairs moved to another zone,
  the trade goes on under another corridor, so its place goes to the largest corridor of its group that has no page (`group_of`). The caps are 12 routes per group and 120 for the groups of
  the first batch (the sixth release published 122 of them: a new corridor of that batch enters only when one of them leaves, as one of ferro-nickel did in the twenty-third), and the batches of later groups keep
  their own caps. No raised cap and no exception for a group (wheat had a thirteenth corridor for that purpose) is needed to keep a published route.
  The corridors are made from the zone of each pair's ports, so since France has its Channel and Atlantic ports (sixth release) the
  corridors of the earlier groups that hold French pairs moved with them: of the 120 generated routes of the fifth release, nine
  changed in their tonnes, pairs and history (cocoa, coffee, soybeans, two of soymeal, two of steel, sugar from East Coast South America to the Mediterranean, and wheat within the Mediterranean, `gen-wheat-med-med`,
  which is now French wheat to Egypt: Fos to Alexandria, 1,451 nm, instead of France to Algeria, 539 nm) and two are no longer generated, both because their corridor was French and
  French steel and wheat load at other ports now: `gen-steel-med-nw-europe` (steel from the Mediterranean to North-West Europe) and `gen-wheat-med-waf` (wheat from the Mediterranean to
  West Africa). Two routes of the fifth release, `gen-sugar-sea-sea` (sugar within South-East Asia, 2.3 Mt) and
  `gen-wheat-canada-west-r-east-asia` (wheat from West Canada to East Asia, 3.8 Mt), would have been pushed out by the cap of 120 and by the cap of 12 routes of the wheat group, not by anything on their side: a route is never put out by a cap (below).
  The four new corridors of the earlier groups are wheat from North-West Europe to West Africa and within North-West Europe, steel from
  the Black Sea to the Mediterranean and rapeseed from Western Australia to North-West Europe. In that release the 133 hand-written routes were identical to those of the fifth, field by field, and no pair of a
  group of the fifth release that has no French end differed from the pairs files of the fifth release in its ports, class, distance or passages. The twenty-third release read the ports of every pair again (section 3), so
  its pairs differ: `test_fncf.py` compares each hand-written route with a digest of the twenty-second release's, without the two fields that follow the pairs (the largest pair of the Route finder and the share of tonne-miles),
  and each pairs file with a digest of the twenty-third's, so that a later change of a port is made on purpose. The notes of the generated routes
  built on a single pair say "pair" in the singular. Two kinds of pair of the groups of the fifth release moved with France's ports without being a
  French grain or oilseed pair: the three Russian pairs of DAP, potash and urea to France changed their discharge port from Fos to Le Havre (3,267 to 1,422 nm: the
  fertiliser rule puts Russia on the Atlantic side, for Ust-Luga), and sixteen pairs of sugar (Mauritius, Thailand, Morocco, Algeria, El Salvador, the United Arab
  Emirates, the Philippines and others, with France, both ways) changed their list of passages with the same ports and the same distance: an open pair now has two
  French options, Fos and Le Havre, and a passage that only one of them crosses (Gibraltar for most of them, the Cape of Good Hope for France to South Africa) is a
  passage the pair "may cross" and no longer one it "has to cross". The "at least" tonnes of the sugar of the fifth release at Suez, Bab el-Mandeb and Gibraltar move by a few kt for this
  reason (`test_fncg.py` G9 lists the sixteen and compares them with the pairs files of the fifth release). A link to a route that ended shows "This route is not in the atlas catalogue" and a
  button to the Freight view, the list of routes by vessel class.

  A generated route is the atlas's own corridor, never a market benchmark: its id starts with `gen-` (group, exporting
  zone, importing zone or region), its name is "Cargo: zone to zone", its source is `atlas`, and its page says
  "Atlas corridor, generated from customs pairs". An end is named for a country, not a zone, when that country holds at
  least 80% of the tonnes of the end (counted by the customs country of the corridor's pairs, not by the country of
  their port: Belarusian potash loads at St Petersburg and its corridor is "Potash: Belarus to North China"), unless the zone's own name
  already says the country ("Eastern Australia", "US Gulf"): the manganese ore of the West African zone loads in Ghana, so the
  corridor is "Manganese: Ghana to North China" and the note gives the shares. The zone "West Africa" is the coast from Dakar to
  Douala, the range of the Baltic Exchange's routes; the Atlantic coast of Morocco, Mauritania and the coast from Kribi to Angola
  ("Central Africa") are zones of their own. The name depends on the data only, so it is the same from run to run. Its ports, vessel class, distance and passages are those of the
  largest pair of its corridor, planned with the same call and the same class list as the lanes and the Route finder
  (`build_lanes._classes_and_plan`), so that the Route finder gives the same ports, distance and passages for that
  pair: the passages are the pair's own (those of its lane, or of its pairs row: the passages that every port option
  crosses, and those that some option or a parallel passage may cross), not those of the drawn line, which is the main
  port option's and may cross more. A test compares them over all generated routes. Its corridor lists exactly the pairs it holds (one entry per exporter), so a pair belongs to one generated
  corridor only; its share of the group's seaborne tonnes, its 2005 to 2024 volume history and, for the classes whose
  cargo base the atlas covers, its share of the class's tonne-miles follow the rules of the hand-written routes. When a
  hand-written route already names some of its pairs, the note says which and how many Mt. The note also says that the
  ports are the atlas's typical ports (an assumption): the route stands for the corridor, not for each pair.

  A hand-written route has ports of its own (a benchmark's named ports, or the terminals its editor chose), which are
  often not the typical ports of the Route finder. Where the largest pair of its corridor runs between other ports, the
  route page says so with that pair's ports and distance ("In the Route finder"); the page says that its own distance is
  for its own ports and that the share, the history and the tonne-miles count every port of the countries of the corridor.
  A corridor entry that does not name a customs group lists the groups of its commodity (`gs`), and a lane or a Route
  finder answer lists a route only when its group is one of them (refined copper is not copper concentrate). The name of a port in `routes_def.json`
  is matched to the port tables; a terminal named for a cargo (the Dongjiakou LNG terminal) is no longer taken for the
  port of the place it names (Qingdao) on a route that does not carry that cargo. Where the match went to another place
  (Portland, Maine for Portland, Oregon; Bilbao for Huelva; Angra dos Reis for Acu; the CPC terminal for the port of
  Novorossiysk; and others), an explicit entry (`PORT_CODE` in `build_freight.py`) names the port; a port the engine's
  table lacks, or places far from the port (Dos Bocas, Kashima), takes the sourced position of the atlas's port asset.
  A drawn line starts and ends at a node of the sea-lane network, not at the port: most lines end within about 100 km of
  their port, because the network has no node nearer. The distances of the lanes and of the generated routes count from that
  node too: 26 of the 479 ports that the main lanes name are more than 100 km from it (Bejaia about 205 km, Kolosori and Ilheus
  about 185 km, Kamsar, Manzanillo and Paradip about 165 km), so a distance from there reads up to 110 nm short. For a route
  written by hand, where
  the nearest node is more than 100 km away (TD9 at Covenas, TD14 at Seria, S8_63 at Paradip, the Kamsar and Acu
  routes), the line is joined to the port by a straight segment that crosses no land of the base map, from the nearest
  node that allows one, and the segment's length is added to the distance. TD6 is routed round the Peloponnese: the
  network's shortest path crosses the Corinth isthmus. The end country of a route (country isolation) is the country of
  its terminal where the port table or the asset records it (the Basrah Oil Terminal is Iraqi although its point is
  nearer the Iranian coast), else the country of the nearest land.
- **Benchmark routes.** Each Baltic Exchange benchmark carries its published definition (`definition` in
  `routes_def.json`): code, vessel, cargo and quantity, load and discharge ports (delivery and redelivery areas for a
  time-charter trip), duration, status with its date and page, and the page and month it was read (the Guide to
  Market Benchmarks, version 7.09, the Baltic Exchange's dry, tanker and gas service pages and its circulars, read in
  November 2026). An ended benchmark stays in the atlas, marked discontinued with its date and the route that replaced
  it. The indices and averages a benchmark weighs in come from `baltic_indices.json` (members and weights as
  published); the route page lists the members and, when the atlas lacks some of them, the share of the weight it has.
  No index value is stored or shown. "Laden days" is the drawn distance divided by the class's assumed laden speed: no
  port time, no canal wait, no ballast leg (the voyage calculator of a route page opens at that speed; see "Voyage
  calculator" below); the route page shows the duration of the definition beside it when the
  definition gives one (time-charter trips and round voyages). A time-charter benchmark whose definition names no
  cargo has no corridor and says so; its line is a laden leg chosen by the atlas or the trace of another route (a
  "stand-in"), and its note says which. The definition says only what the document says: most dirty-tanker
  definitions give a tonnage and no cargo name, so the table reads "cargo not named in the definition", and the cargo
  tag "crude oil" is the atlas's reading, said in the route's note on its cargo. The parcel and the duration tiles carry
  the year of their document; the three LNG benchmarks give the capacity of their standard carrier, shown as "Vessel
  size", not a cargo size. The Baltic Exchange's website terms restrict copying its content: the atlas states each
  definition as facts (ports, quantities, durations, weights, dates) in its own words with a link to the document, and
  every benchmark page says that the definition is the Baltic Exchange's, that the atlas is not affiliated with it and
  that index values are proprietary and not shown. In November 2026 the atlas has 90 benchmarks (85 active, 5 ended):
  56 give a cargo size, 54 have a corridor of customs pairs, 48 a corridor share and 53 a volume history. Every
  benchmark without a share says why; TC11, TC22 and TD34, whose flows a generated corridor counts, link to it.
- **Curated tables.** Some rules are entered by hand and are Atlas judgements, not figures from a
  dataset: the mode lists (`modes.py`), the gateway rows and coast rules (`gateways/*.py`), the
  transit ports (`gateways/energy.py`), the vessel class rules and the draught tables
  (`vessel_rules.py`), the gates and routing constants (`routing.py`), the benchmark route
  definitions (`routes_def.json`) and the vessel size ranges (`vessel_classes.json`). Each entry
  gives its reason and, where a page was read, the page. The size ranges are conventional industry
  ranges, not a single authoritative table; `pipeline/freight/NOTES_routes.md` lists the pages read for the
  benchmark definitions and what they could not settle.

### Voyage calculator

A route page that describes a laden voyage has a folded block "Voyage calculator" (`web/src/components/views/RouteVoyage.tsx`,
the arithmetic in `web/src/lib/voyage.ts`). It is a calculation on figures the visitor types. It is not a market rate, not a
quote and not a Baltic Exchange assessment, and the atlas stores and publishes no result of it. It runs in the visitor's
browser on files the page has already loaded: it adds no request, no data file and no scheduled job. What the visitor types
stays in the memory of the page, by route, until the page is reloaded; it is written neither to the address of the page nor
to the browser's storage, so a copied link carries none of it. It gives two results: the freight, in USD a tonne, that covers
a hire the visitor types, and the time-charter equivalent, in USD a day, of a freight the visitor types.

The formulas, with Q the cargo (t), Dl and Db the laden and ballast distances (nm), vl and vb the speeds (kn), cl and cb the
fuel a day (t), P the port and canal days, Fp the port fuel (t), p the bunker price (USD/t), H the hire (USD/day), F the
freight (USD/t) and c the total commission (% of the freight). One knot is one nautical mile an hour.

```
Sl = Dl / (24 * vl)             laden sea days
Sb = Db / (24 * vb)             ballast sea days (0 when Db is 0)
T = Sl + Sb + P                 round-voyage days
M = cl * Sl + cb * Sb + Fp      tonnes of fuel
B = M * p                       bunker cost, USD
X = tolls + portcosts           canal tolls and port costs, USD
k = 1 - c / 100                 what is left of the freight once the commission is taken off it
freight = (H * T + B + X) / (Q * k)   the freight that covers the hire H, USD/t
TCE = (F * Q * k - B - X) / T   the time-charter equivalent of the freight F, USD/day
```

A result is empty when one of its inputs is empty or is not a number above zero. A ballast distance of 0 needs no ballast speed
and no ballast fuel. Port and canal days, port fuel, canal tolls, port costs and the commission may be zero; a commission of
100% or more is refused. A time-charter equivalent below
zero is shown with a minus sign. Without a cargo size the two results are empty and the days, the fuel and the bunker cost are
still given; without a bunker price the results are empty and the days and the fuel are still given.

Which routes have the block. A route has none when it is: a round-voyage benchmark; a time-charter trip, a benchmark defined
from delivery to redelivery with a duration; a trip drawn as its laden leg; a stand-in trace or an ended benchmark; a container
route (freight is per TEU, with no standard vessel). For the first four the distance of the page is not the voyage the
benchmark defines, or the benchmark no longer exists, and the calculator would answer another question than the page asks.
The number of routes that have a block is not written here: it moves with the routes, and a test compares the reasons with the
code.

What each field starts from. Every default has its source and its year beside it in the block, and a field that no file holds
and the atlas does not supply starts empty.
- Cargo, t: the parcel of the benchmark definition, when the definition gives it in tonnes (source and year of the definition;
  the smaller one, and the line says so, when the definition allows two sizes, as C5 does); else empty (a route whose definition gives the capacity of its carrier, not a cargo, has none).
- Laden distance, nm: the distance of the routing chosen, as the Distance tile shows it (the SeaRoute network, with the year of
  its edition, as on the tile). The
  routing is the main one or an alternative that has a distance of its own; the parallel passages listed beside a route have
  none and are not offered. The distance is shown, not typed.
- Ballast distance, nm: the laden distance of the routing chosen, an Atlas estimate (source id `atlas`, with the year of the
  edition of the laden distance): the ship is
  taken to return in ballast by the same routing. The benchmark definitions give no ballast leg. It is wrong for a backhaul and
  differs from the Baltic's own time-charter equivalent, which counts a ballast leg from a named starting place to the loading
  port. The visitor types another distance, or 0.
- Speeds and fuel, kn and t a day: the block opens at the laden speed of the page, the one its "Laden days" are counted at, so
  that the block and the page give the same days. The speed in ballast and the fuel are those the Baltic Exchange gives for the
  standard vessel of the class at that laden speed, as the class page states them (`std` in `vessel-classes.json`: source, year
  and page there; `more` holds the slower speeds: three for the Capesize, one for the Kamsarmax and for the Handysize, the last two from
  a second page, `moreSrc`, that quotes the Baltic's guide; none was found for the Ultramax on a page that opens). The visitor picks
  another speed of the standard vessel from a list, or types one. Nothing is scaled: at a speed the Baltic's page does not give,
  that of the page included, the fuel fields start empty (the ballast speed then starts at the laden one, an Atlas estimate) and
  the visitor types the fuel. Only the fuel-oil figure is used.
  A class that has no standard vessel of its own takes that of the class its benchmark names (Supramax: Ultramax; Panamax:
  Kamsarmax; Newcastlemax: Capesize), and the block says which. A class with none (the mid-size gas carrier, the chemical
  tanker) takes the laden speed assumed for the class, the one the page's laden days use (Atlas assumption), the same speed in
  ballast (Atlas estimate), and no fuel. The LNG carrier takes its speed but no fuel: the benchmarks the atlas shows, BLNG1-174 to
  BLNG3-174, are defined for a carrier "burning LNG fuel" (Guide to Market Benchmarks, version 7.09; the older BLNG1 to BLNG3
  say "burning marine fuel oil to reposition"). The guide gives two figures for the same ship, tonnes of marine fuel oil and
  cubic metres of LNG a day; the atlas holds the fuel-oil figure only, and a fuel-oil figure would not describe a ship that
  burns LNG: the standard vessel of the class is the Baltic's LNG carrier of 174,000 cbm, whose benchmarks are defined
  "burning LNG fuel", so the fuel fields start empty.
  All of these figures are read through one function (`standardVessel`), so that a single line switches them off.
- No default: port and canal days, port fuel, bunker price, port costs, canal tolls, hire, freight, total commission. They are typed. The
  atlas stores no bunker price and no rate: the sources of the kind are proprietary (see "Freight rates that are not stored",
  section 7).

Counted as zero when empty: port and canal days, port fuel, canal tolls, port costs, total commission. The block names the ones that are empty.
Not counted, unless the visitor puts them into the port costs: a weather allowance, insurance, demurrage and
despatch, off-hire, charges for emissions or ballast water, dues of passages other than the two canals (the Turkish straits,
for example, which some routes cross), and any gas oil that a standard vessel's description adds to its fuel oil. Port fuel is typed in tonnes and counted at the bunker price. The Baltic Exchange's own time-charter equivalent
(Guide to Market Benchmarks, Appendix 3) counts fuel burned in port, a weather allowance and commissions, with the port costs
and the voyage costs it lists; this calculator counts only what is typed, and its result is not that value, whatever it is named.
A standard vessel is the Baltic's reference ship, not the ship of any real voyage.

Canal tolls. The field "Canal tolls, round voyage, USD" appears when the routing chosen crosses the Suez or the Panama Canal
(the routing chosen, not the parallel passages listed beside it), and the visitor types the tolls of the whole round voyage.
No toll figure is held or copied. The Panama Canal Authority's tariff
(https://pancanal.com/en/maritime-services/maritime-tariff/) depends on the size category of the vessel and the locks used,
and differs for a vessel in ballast. The Suez Canal Authority's tolls table
(https://www.suezcanal.gov.eg/English/Navigation/Tolls/Pages/TollsTable.aspx) loads its rows for a chosen category and dates,
says that the rates apply "according to the vessel's actual condition upon transit", and lists periodical circulars that renew
the rates of categories of vessel. The atlas holds neither a size category nor the circulars in force. Neither site states that its tariff may be republished: the
Panama Canal Authority's Terms of Use (https://pancanal.com/en/terms-of-use/, read on 25 November 2026) say that "their
copying, distribution, transmission, reproduction or publication for commercial or lucrative purposes is prohibited" and that
their use for such purposes "requires prior express authorization from the Panama Canal Authority"; the Suez Canal Authority's
pages carry the line "Copyright 2017 | All Right Reserved Suez Canal Authority" (read on 25 November 2026), and no page read
states terms of reuse. The atlas links the two pages from the field and credits them in NOTICE.md; they are linked, not copied, and they are
not entries of the registry of sources, which lists the sources of figures.

The Baltic Exchange's terms and this use. The calculator computes, in the visitor's browser, with the speed and the fuel of the
Baltic standard vessels that the class pages already state; the atlas stores no figure derived from them, shows no index value
and offers no download. It is a new use of figures the atlas already states as facts, and the decision of 24 November 2026 on
the Baltic Exchange's facts covers the facts shown on the site, not a computation with them: this use is a choice made without
the owner, listed in PROGRESS.md. What the Baltic's pages say, read on 25 November 2026: clause 5.1 of its Terms and Conditions
(https://www.balticexchange.com/en/site-services/terms-and-conditions.html) says that no part of the website or its content "may
be copied or reproduced (except for your personal use), shared with third parties, reverse engineered, reverse assembled, or used
to create any derivative work (whether in physical or electronic form) without the prior written consent of the Baltic except to
the extent specifically permitted under the terms of the level of your subscription for Baltic Data as set out in the Baltic Data
Policy". The Data Policy (https://www.balticexchange.com/en/site-services/data-policy.html) says that its subscribers "have access
to a range of indices and other market data produced by the Baltic" (clause 1.2), and that the holder of a licence shall not
"display Baltic Data on any intranet or public website" and shall not "use ... Baltic Data to create derived data, including
pricing data or other information that would be created in whole or in part from Baltic Data" (clause 2.2.3, a Restricted Baltic Data
Licence; clauses 2.3.3 and 4.2 are close in wording, for a Full Baltic Data Licence and for a client of a channel partner).
Neither page says whether the descriptions of the standard vessels are Baltic Data, or whether a reader without a licence is bound
by the policy: that is not settled. If the owner answers that the calculator may not use them, one line (`standardVessel`) leaves
the fuel fields empty and takes the list of speeds away. The `baltic` entry of the registry names this use.
- The block says "not a Baltic Exchange assessment", and its tiles are named "Freight to cover the hire" and "Time-charter
  equivalent" of the figure typed; they cite no source because they are calculations.

### Ports of loading and discharge from official statistics

The paragraph "Typical ports (Atlas assumption)" above gives every lane one port of loading and one of discharge, or "Port not known", and the lane page says that no source splits the trade
between ports. For the exports of the United States, official statistics say more, and the lane pages and the United States country page show it:
the share of each customs district in the group's exports, in the year the source holds. Where the file has the destination of a lane, the shares also choose its
loading port (A7). The file is `data/freight/port-split/usa-load.json`, written by
`pipeline/freight/build_port_split.py` at a release (nothing scheduled runs it); the builder prints, at each run, the groups it built with their year, the number of
places and destinations and the ratio of the check below, the groups it left out and why, the lanes of the United States with an entry and without, and the lane
groups with a lane of the United States and no split. A row of the file is `[place, figure]`, largest first, at most six places and one row `*` for the others; no
share is stored, the page computes it from the rows. `pacific` has, for each destination, what left from all the places of the Pacific side of the country (Alaska, Washington, Oregon,
California and Hawaii; an LNG terminal by its longitude), those of the row `*` too: the lane builder cuts the tonnage by coast from it. Every object of the file has the source id `atlas` (the sums and the shares are the atlas's) and names the
registry entries of the original data in `inputs`: `census-exports` for the Census Bureau's export detail file, `eia-coal` for the EIA's coal file.

- **A1. The groups and the headings.** The lane groups are CEPII BACI's, in HS 1992 six-digit codes (`pipeline/trade/hs_map.py`); the Census Bureau's file holds Schedule B
  of its year, which is HS 2022 (soybeans 120100 became 120190 and others, refined products 271000 became several codes of heading 2710). One typed table,
  `SCHEDULE_B` of `pipeline/trade/us_districts.py`, gives each group the headings that a code of the file starts with: refined products 2710, LPG 271112 and 271113,
  corn 1005, soybeans 1201, wheat 1001, sorghum 1007, soybean meal 2304, rice 1006, cotton 5201 and ferrous scrap 7204. A test checks that no heading of the table
  starts a code of another group of `hs_map.py` and that LPG matches 271112 and 271113 and not 271121. A group that the table does not name has no split: crude oil and coal
  come from their own sources (A8), and the fertiliser groups are left out because their headings are shared by several groups, so that a split would count a
  code twice. The check of a group is an Atlas assumption: the vessel weight of the cache over all destinations must be between 0.5 and 2.0 times the tonnage of the
  group's main lanes of the United States in the lane files (the two are two measures of one trade, the Bureau's shipping weight and CEPII BACI's customs tonnage); a
  group outside is left out and printed with its ratio, because a share of the wrong cargo is worse than none.
- **A2. Vessel shipping weight only.** The weight is the Census Bureau's vessel shipping weight (`VES_WGT_YR`, in kilograms). The containerised vessel weight
  (`CNT_WGT_YR`) is a part of it and is never added: adding it counts every container cargo twice. The air weight is not read. A shipping weight is not a net tonne and
  is not CEPII's tonnage, so only shares are printed, never the Bureau's tonnes beside a lane's. The extractor checks on every record of the file that the container
  weight is not above the vessel weight and that the vessel value is not above the total value (which is what shows that the two vessel fields are read in the order the
  file has them, not the order its layout member lists), and stops, writing nothing, on a file whose year has no layout entry.
- **A3. A district is not a port.** A customs district is a region of the Bureau's geography that holds several ports, and the file gives nothing finer. A place of the
  file names its district or terminal as the source writes it (district names in sentence case: the rule, `sentence_case` of `us_districts.py`, adds no word the file
  lacks). The port that a lane loads at is a port of its district that a page names for the cargo (A7), and the lane page says "a port of the first district above", never that the district is that port. Roberts Bank
  is no port of a district: the page says that it is in Canada, where the coal of the district of Seattle loads after it crosses the border by rail.
- **A4. One table of Census countries.** A destination of the file is a Census country code, matched to the atlas's ISO3 by the one table of the atlas
  (`pipeline/cache/census_country_iso.csv`, built by `pipeline/trade/census_countries.py`). A code that names an aggregate, an area or no country of the atlas has no
  entry in `to`; the builder prints the codes with weight that no ISO3 matches.
- **A5. The year.** The year of a group is the latest year its source holds that is not after the lane file's year, and the block states its own year, which may be
  earlier than the lane's.
- **A6. No entry, no block.** `to` has an entry only for a destination of a lane that exists when the file is built and for which the source gives a weight. A lane
  without an entry shows no block and no placeholder. A later run of the lane builder can remove a lane: the entry of a lane that no longer exists is ignored by the
  pages and printed by the builder, and no check of the validators requires that a lane has an entry.
- **A7. The shares choose the loading port.** A lane whose destination is in the file loads at a port of the district with the largest share, and at the ports of the two largest, with the
  shares of these districts, when none has half of the tonnes ("The loading port of a United States export", above). The geometry, the distance, the days and the passages are those of the first port. The lanes are
  built from the split and the split lists the destinations of the lanes: after a change of either, the lanes are built, then the split, then the lanes again when a destination was added.
- **A8. Three bases.** The groups of the table of A1 are the Census Bureau's vessel shipping weight; crude oil comes from the cache of the Census Bureau's crude oil
  quantity by district (all destinations, in barrels, no destination in it, so the block says "all destinations"); coal from the EIA's file by customs district and
  destination, both ranks added (the lane group `coal` is all coal), in tonnes. Where the file of a source is absent the group is skipped and printed. The three bases
  differ and only shares are shown. The builder can also take a group by terminal from a cache that is not in the repository, so that no page shows one.
- **A9. A mixed lane.** A lane whose `mode` is `mixed` (the United States to Mexico) is carried partly by rail and road: the weight of the file is the vessel
  part only, and the block says so.
- **A10. The imports.** `data/freight/port-split/usa-discharge.json` is the same for the imports of the United States, written by `pipeline/freight/build_port_arrivals.py` at a release
  from the Bureau's port file of the imports (registry entry `census-port-imports`, December 2024: year-to-date vessel shipping weight of general imports by six-digit code, country of
  origin and customs port of unlading), which `pipeline/trade/us_port_imports.py` sums into a small tracked cache. The codes of a group are those of `hs_map.py` carried to the
  nomenclature of the file (HS 2022), typed where they differ. `all` has the districts of all the sellers together, `from` the seller of every main lane and of every smaller trade that passes the floor ("The port of arrival of a United States import", above), with its districts, `pacific` what landed on the Pacific side, and `port` names, for the one or two districts that the trade needs,
  the customs port that received the most and its part of the district. The check of a group is that of A1, over all the sellers that the atlas brings by sea; two groups fail it and are kept, with
  the reason in the program: CEPII BACI reconciles the two declarations of a trade code by code, and a cargo that the seller and the buyer put under two codes of a group counts under both. Colombia
  declared 1,250.0 kt of coal under 270112, the United States 39.9 kt under 270112 and 854.4 kt under 270119, and the lane adds 1,112.7 and 854.4 kt; the 153.7 kt of sulphur from Saudi Arabia
  are the 100.0 kt that it declared under 280200 and the 53.7 kt that the United States declared under 250300 (UN Comtrade, 2024).
- **A11. Two measures of one trade.** A lane's tonnage reconciles what the seller and the buyer declared, code by code; the weight of A10 is what the United States recorded at its ports, and the Bureau
  warns that a weight can be left out so as not to disclose one company's trade. Where it recorded less than half of a lane's tonnage (coal of Colombia, MAP of Morocco, steel of Indonesia,
  sulphur of Saudi Arabia), the page says which part. A smaller trade has no such page: the floor alone holds it, and twenty of them (1.2 Mt, the refined products of Chile and of Ecuador first) have between a tenth
  and a half of their tonnage on record.

The Census Bureau's Public-Use Statement, on "Citing our Data, Tools, Technical Documents and Research" (<https://www.census.gov/about/policies/citation.html>, "Page Last
Revised - February 24, 2026", read again on 2 December 2026), says: "Data users who create their own estimates using data from disseminated tables and other data should cite
the Census Bureau as the source of the original data only." The shares here are such estimates: the atlas cites the Bureau as the source of the original data, says that the
sums and the shares are its own, and publishes no row of the file, no value in dollars and no container weight, and offers no download. The Bureau's page on open
government (<https://www.census.gov/about/policies/open-gov.html>, "Page Last Revised - July 8, 2026") says: "The U.S. Census Bureau publishes its data as open data,
meaning it is freely available for use and re-use by the public." That sentence is about the Bureau's data in general: no public domain, no open licence and no "free to reuse"
is stated of the export file or of the port file of the imports on any page read, and none of those words is used of them. The results are not endorsed or certified by the Census Bureau.

**The block of the imports.** On the page of a main lane into the United States the block is called "Customs districts of arrival". It has the same line of shares, the same line under it and the same
source line, and one sentence that says at which port the lane ends, which customs port it stands for and what part of the district that customs port received; where no district has half of the
arrivals, it says so and gives the port of the second district too. A second sentence gives the part of the lane's tonnage that the United States recorded, where it is less than half (A11) and
the file is of the year of the lane. With no arrival by ship on record the block is one sentence alone. On the country page of the United States the line "Districts" stands under the ports of each import group as under those of the
exports, for all the sellers together. The ports above it are those of each trade: the port of the district with the largest share of that trade, for the lanes and for the smaller imports of which the
Bureau recorded enough, and the usual port of the cargo for the others. So the two do not have the same shares; the note
of the block says so. The word beside a port there ("page names the cargo", "general port of the country") is that of the larger part of its tonnes. Under "Typical ports",
a lane that has two ports of the United States, where it loads or where it lands, prints beside each the share of its customs district ("its district: 35.2%"). `validate-freight.mjs` holds each of
these lanes to its file: ports, shares, source, year and month of reading.

**The block on the pages.** On the page of a lane whose exporter is the United States, directly under "Typical ports (Atlas assumption)", a block "Customs districts of export"
prints one wrapped line of the places of the group's list with their shares, five at most and then "Other", under it a line that says what
a share is a share of and in which year, then one sentence on the port the lane is drawn from, then the source line. The block states its own year (A5), and in a History year of the timeline
it stays, with the tag "latest" on its title, as the other blocks that do not follow the timeline do. The groups it
shows are those the file holds for the lane's group and destination: the groups of the table of A1 and coal, and crude oil (all destinations); a lane whose group or destination has no entry shows nothing, and the page then keeps the sentence "No source says how this trade splits
between ports ...", byte for byte. On the United States country page, under the "Load" line of each export group that has an entry over all destinations, one line
"Districts" gives the five largest shares and, in a muted clause, the source, the year and what a share is a share of; every other country is
unchanged. What the block shows is a share: of the vessel shipping weight for the Census groups, of the tonnes for coal, of the barrels for crude oil; the three bases are
named in the line under the shares (on the country page, in the muted clause of the line of districts) and never mixed. It does not show the tonnes of the file beside the lane's tonnage, a value in dollars, a row of the Bureau's file or
a download. The gateway sentence replaces, for these lanes only, the sentence that says no source splits the trade. For a lane whose loading port the shares chose (basis `measured`)
it says that the lane is drawn from that port, a port of the first district above; when no district has half of the shipments it says so and names the port of the second district too. For a lane
drawn through its principal gateway (the lane files' basis `open` or `rule`: crude oil, and a destination the file does not have) it says that the split above is a statistic of the whole country's exports, not of this lane's
cargo, and that the lane is drawn through its principal gateway, the first port listed, the atlas's choice. For a lane whose cargo a page names at its gateway (`single`)
it says that the lane is drawn through that port, the port a page names for this cargo (Atlas assumption), and that the shares above are a statistic of the whole
country's exports. For a mixed lane it adds that the weight is the sea part only and that the trade also moves overland (A9). The shares are rounded to whole percent each by
its own value, so that the printed parts of a list can differ from 100 by a unit or two; a share above zero that rounds to nothing is printed "<1"; a place whose key has no
name in the file is never printed as a code and its share is put with "Other".

The words that are printed: "customs district" (the Bureau's and the EIA's word for the unit of their files), "vessel shipping weight", "share", "A district groups several
ports", "Commodity Flows Atlas estimate (derived; method in About)" on the source line (which names the Bureau, or the EIA, as the source of the original data and says that the shares are computed by the atlas) and
"Atlas assumption" on the gateway sentence of a lane whose cargo a page names at its gateway. The words that are never printed: "public domain" of the Census file, and "largest" or "main" of a district (a district is a region of
the Bureau's geography, not a port): the page says "the first district above". The block is an estimate of the atlas made from the Bureau's data under its Public-Use Statement, quoted above: if the owner reads the
Statement otherwise (open question 27 of `PROGRESS.md`), only a CSV would have to be withheld, and the block offers none, so nothing on the pages changes.

## 4. Vessel classes per lane

Typical classes follow standard practice: cargo size, loading and discharge port draft, and canal
limits. The rules are in `pipeline/freight/vessel_rules.py`. Three of them come from the port where a lane starts or ends (`reach()`). The locks between Montreal and
Lake Erie take ships of up to 225.5 m by 23.77 m, with 8.08 m of draught (Great Lakes St. Lawrence Seaway System,
<https://greatlakes-seaway.com/en/the-seaway/facts-figures/>, read on 30 December 2026): a lane of Chicago, Cleveland or Duluth-Superior has the Handysize alone, and of that class only the narrow
ships pass. Tankers of more than 125,000 deadweight tons bound for a port of the United States may not enter Puget Sound (33 CFR 165.1303,
<https://www.law.cornell.edu/cfr/text/33/165.1303>, read on 30 December 2026): a lane that ends there has the Aframax and no Suezmax or VLCC. Izmail, on the Danube, takes ships of up to 150 m by 30 m, with 7 m of draught and 7,000 deadweight tons (fact sheet of the port, Danube Commission, 7 July 2022,
<https://www.danubecommission.org/uploads/doc/Solidarity_UA_EU/Factsheets/Port_factsheet_Izmail_07.07.2022.pdf>, read on 30 December 2026): the fuel that lands there has the chemical tanker alone, the one tanker of the atlas whose band
starts under that size (5,000 dwt). Examples:

- Pilbara and Brazil iron ore to China: Capesize, with Valemax-type VLOCs for Brazil.
- Peru and Chile iron ore, on a lane of more than 3 Mt a year: Capesize, with Newcastlemaxes for Chile. The berth of San Nicolas in Peru takes ships of 200,000 dwt, and
  ore left it almost only in Capesizes in 2025 (MundoMaritimo, 6 October 2025, quoting BRS); CMP of Chile loads 150,000 to 200,000 t a ship (its sustainability report
  for 2025) and received Newcastlemaxes in March 2025 (Portal Minero, 8 April 2025). These lanes read Supramax and Panamax before release 23.
- Indonesian coal: Supramax and Panamax (shallow loading, barge transhipment).
- Black Sea wheat to the Mediterranean and Middle East: Supramax and Handysize.
- Middle East Gulf crude to Asia: VLCC.
- LPG: a VLGC parcel is 44 kt (the Baltic BLPG reference vessel), so a lane that loads less than one
  parcel a week (2.29 Mt a year) does not keep a VLGC busy. Short hauls (under 1,000 nm) are served
  by mid-size gas carriers (25,000 to 50,000 cbm), with the VLGC second when the lane is large;
  medium hauls (under 3,000 nm) of small lanes by mid-size carriers, then VLGCs; long hauls and
  large lanes by VLGCs. The two distances are Atlas assumptions.
- Refined products: the lane is one commodity (HS 2710), so the rule cannot tell gasoline from diesel or fuel oil and
  names no product. A haul of more than 5,000 nm on a lane of more than 3 Mt a year: LR2 first, then LR1 and MR; any other
  lane: MR first, then LR1. The two thresholds are Atlas assumptions. The table "Products by country" (section 10) is a
  demand table: it does not say which product a lane carries.
- Palm oil and soybean oil: MR first, chemical tanker second. Vegetable oils move in chemical tankers, and the Baltic
  Exchange assesses their freight basis 40,000 t shipments (Baltic Chemical and Agricultural Oil Assessments), the
  size of the MR benchmark cargoes (35,000 to 40,000 t) and more than the largest chemical tanker of the Wikipedia
  scale (35,000 dwt), which is why the MR comes first.
- Ammonia, UAN solution and phosphoric acid are not dry bulk. Anhydrous ammonia is a
  refrigerated liquid and goes in gas carriers like LPG: the mid-size gas carrier first, the VLGC second. UAN solution and
  phosphoric acid are liquids and go in chemical tankers: the chemical tanker first, the Handy tanker second. These
  classes are an Atlas assumption: no page was read for the class of these three cargoes, and the lane, route and
  country pages call them "typical" like every other. The other new fertilisers (MAP, superphosphates, NPK and the two-nutrient compounds, ammonium sulphate,
  ammonium nitrate and ammonium nitrate with limestone, potassium sulphate) and sulphur take the class of urea, DAP and potash: Supramax first, Handysize
  second. The three liquids are compared with the tankers of IMF PortWatch in the chokepoint estimates, the others
  with its dry bulk ships.
- The grains, oilseeds and pulses added in the sixth release fall in the families that exist. Barley, sorghum, sunflower
  seed, sunflower meal, rapeseed meal and dried pulses are dry cargo like wheat, corn and soybean meal and take their rule
  (Supramax and Handysize, with Kamsarmax first for a lane of more than 1 Mt from the United States, Brazil, Argentina,
  Canada or Australia). Sunflower oil and rapeseed oil (with the safflower and mustard oil of the same codes) are vegetable
  oils and take the rule of palm oil and soybean oil: MR first, chemical tanker second, and the tanker comparison of the
  chokepoint estimates. No new rule was written; the classes are Atlas assumptions as for every lane, and the vessel
  catalogue lists the sunflower and rapeseed pages among the cargoes of the classes concerned.
- The metal bulks added in the sixth release fall in the rules that exist. Ferrous scrap, chromium ore, pig iron,
  direct-reduced iron and coke take the rule of steel: Supramax first, Handysize second (parcels of a few tens of thousands
  of tonnes in geared handy bulk carriers); the four ferro-alloys with lanes (ferro-chromium, ferro-manganese,
  silico-manganese, ferro-silicon) take the rule of the minor metals that sail in bags and boxes: container ship first,
  Handysize second, and are compared with the container, general-cargo and ro-ro ships of PortWatch in the chokepoint
  estimates, the others with its dry-bulk ships. These classes are Atlas assumptions: no page was read for the class of
  these lanes. The vessel catalogue lists the new pages (and the metallurgical coal page, for coke) among the cargoes of the
  classes concerned.
- Where only one group of a page sails in a class, the class page names the product on the cargo chip and the chip still opens the page
  (`cargoLabels` of `vessel_classes.json`): the Urea & nitrogen page is "Ammonia" on the gas carriers and "UAN solution" on the
  chemical and handy tankers, the Phosphate page "Phosphoric acid" on the tankers, the Sunflower and Rapeseed pages the oils on the tankers, and the
  Metallurgical coal page "Coke" on the Supramax and Handysize.

These are labelled "typical" in the interface (lane and route tooltips, the route list, the lane table and its CSV
column `typical_vessel_class`); a benchmark's class is the class of its definition and is not called typical. They are not measured shares of each class: no free source measures how
a trade splits between vessel classes (that would take ship-by-ship tracking, which the atlas does not use), so the
class of a lane, a country pair or a route is a rule, not a measurement.

Class pages. Each size band names the page that supports it and the year of that page (Wikipedia's ship-size
articles, the Wilhelmsen page of LPG carrier sizes); where the Atlas sets a whole band itself, so that the bands of one
segment neither overlap nor leave a gap, or because no page read gives a band, the band is labelled "Atlas convention";
where it sets one end only, the line keeps the page and its year and adds which end is the atlas's ("lower end: Atlas
convention", "upper end: Atlas convention"). The band's note says which page gives what.
Classes defined by a port or a cargo (Newcastlemax, Kamsarmax, LR2, chemical tanker) sit inside or beside the
size steps on purpose; large gas carriers (50,000 to 70,000 cbm) are left out because no lane rule uses them. The
typical size is a page's figure where one is given (a Baltic Exchange standard vessel, a Wikipedia article:
Newcastlemax takes the article's 185,000 dwt), else an Atlas convention, labelled so (Panamax 74,000 dwt and Supramax
58,000 dwt, the sizes in the names of the Baltic's derived P4TC and S10TC averages, for which the Baltic describes no
vessel). The standard vessel gives the figures of the Baltic Exchange's standard ship of its time-charter routes:
for dry bulk from its dry services page, for tankers and gas carriers from its Guide to Market Benchmarks (version
7.09, December 2025), stated as facts in the atlas's words with a link to the page (the Baltic Exchange's site terms
restrict copying; see the `baltic` entry of DATA_SOURCES.md). The Suezmax adds the beam of Wikipedia's typical ship;
the VLOC, which has no Baltic standard vessel, shows the typical ship of its Wikipedia article. A size band, a typical size or a typical
ship taken from a page that carries no date (a Wikipedia article, the dry, gas and chemical service pages of the Baltic Exchange) is labelled
"read YYYY", the year the page was read, never the year of the figure: its record in `vessel_classes.json` carries the month (`read`,
`typicalRead`) and no year, and a test holds the rule (a page record whose own note says "read in <Month YYYY>" has the month, no other record
does). The Baltic's Guide to Market Benchmarks keeps the year of the guide, the ship manager's page the year it says it was updated (2024), the
version of an article its year, and an Atlas convention the year it was set. Every saved copy of a page that a record calls undated was opened for a
visible date of publication or update: the Baltic Exchange's service pages show none (the saved copies of 23 November 2026), a Wikipedia article carries no date of its own and is
labelled "read <month year>", the month the atlas read it (a rule of the atlas, listed under "Choices made without the owner" in PROGRESS.md). Laden days use the assumed laden service speed of the class, not the
standard vessel's speed; the voyage calculator of the route pages opens at the same assumed speed ("Voyage calculator" in section 3). A class page lists the routes of its class, ended benchmarks last, then, under "Also served
by", routes of another class that it also serves (the Kamsarmax benchmarks on the Panamax page, the palm oil route on
the chemical tanker page); choosing a class in the side panel shows both. The world fleet is UNCTADstat's count by ship type
(oil tankers, bulk carriers, container ships), rebuilt by `pipeline/freight/fleet.py`: it covers every ship of the
type, not one commercial class, whose fleet, age and orderbook are not published for free.

Constraints and canals. Each statement of the "Constraints" and "Canals" blocks of a class page has the page it rests on, linked at its own
address, with the date that page carries or the month it was read: the EIA's Today in Energy article carries its date, the Panama Canal Authority's
release of the Neopanamax draft carries its date, the ship manager's page says when it was updated ("updated 22 February 2024"), a Wikipedia article
or a service page of the Baltic Exchange carries none and is "read <month year>", and the Baltic's Guide to Market Benchmarks keeps the year of the guide. A figure is kept only when a page that was read
holds it, in that page's own numbers and terms (a draft of 66 feet is 20.1 m: the EIA article gives the feet, Wikipedia's Suezmax article the metres and the
wetted section; the Neopanamax draft is the Authority's 15.24 m, where Wikipedia's Panamax article rounds it to 15.2 m; the Panamax article gives 32.3 m as the
greatest width of a ship in the original locks and 51.25 m as the greatest beam of a New Panamax ship, so a statement says "wider than the greatest width of a
ship in the original locks", never that a ship is wider than the locks, which are 33.5 m and 55 m wide); a statement that no page read
supports is not published, and a page is never cited for a figure it lacks. The statements that say how the Atlas rules treat a class (the classes
barred from a canal when laden, and the others, which transit) are the atlas's own: the source line names them "Atlas rules", with the year the
rules were set, and a test compares each text with the lists of classes barred from the Panama and Suez canals in `pipeline/freight/routing.py`
(`NO_PANAMA`, `NO_SUEZ`); a class whose canal text is "No restriction applied by the Atlas rules" has no source line for that canal. The rules
apply nothing else to the two canals (the draught rule of `vessel_rules.py` is for straits, and `CAPE_PREFERRED` only chooses the Cape of Good Hope
when it costs no more than `CAPE_MAX_EXTRA_DAYS` more days), so no text says that the Atlas compares a ship with a canal's limit: where a text puts a ship's size beside a
limit, both figures are the pages' and the source lines are theirs. Every
statement that rests on a page has the passage it rests on quoted, word for word, in
`pipeline/tests/fixtures/vessel_statements_quotations.json`, and a test holds each figure of the statement to its quotation. A statement is in the
atlas's own words: tests hold it to runs of five words at most with its passage, and with the saved page where the machine has it, and every other
text of the vessel file to such runs with the passages of the fixture, whatever the page; only the EIA's pages, which are public domain, may be
repeated. The comparison of each quotation with its saved page runs only on the machine that holds the saved pages (they are not in the repository), so on
GitHub's machines it is skipped:
there the test holds the figures to the quotations and the Baltic's quotations to the route definitions, and the quotations are compared with the pages by
hand, at the January reading of the pages (`docs/UPDATING.md`).

## 5. Shares

- **Route share of a commodity's seaborne trade** = corridor volume ÷ world seaborne volume of
  that commodity, both from BACI for the latest year. The corridor is the set of origin and
  destination countries the route represents, listed per route in `routes_def.json`. It is a
  country-pair volume (all ports and vessel sizes, not the route's own ports), so routes that share
  a country pair show the same tonnes, and the figures of such routes are not additive.
  - A customs group is counted once per country pair and route (thermal and metallurgical coal
    are one group, "coal").
  - A pair that moves both by sea and overland counts for its part by sea when a source gives the split, and is not counted
    when none does; the note gives the tonnage left out. A
    corridor with no seaborne tonnage at all but a mixed one (Russian crude to China, route
    `kozmino-china-espo`: 108.5 Mt in 2024, all modes) gets no share: its page gives the all-modes
    volume, and its history is labelled "All modes".
  - A share that rounds to 0.0% is not shown: the route page says "n/a" with the reason (corridor
    too small, no seaborne flow, or no corridor for that benchmark).
- **Route share of vessel-class activity** (Atlas estimate) = corridor tonne-miles ÷ total
  tonne-miles of all routed seaborne pairs of the latest year whose typical primary class belongs to
  the same size family (for example Capesize, Newcastlemax and VLOC together). Tonne-miles are the
  pair's tonnes × the routed distance of its main port option (pairs table).
  - It is published only for Capesize (with Newcastlemax and VLOC), VLCC, LNG carriers and VLGC,
    where the atlas's commodity list covers nearly all of the class's cargo. For the other
    classes (Handysize, Supramax, Panamax, the smaller tankers) the main cargoes are outside the
    atlas, so no share is shown.
  - Routes that share a corridor (C3 and the Valemax route, for example) count the same tonnes.
- **Lane share of seaborne trade** = lane volume ÷ the group's seaborne tonnes. A mixed lane has
  none (its tonnage is for all modes).
- **Lane share of destination imports** = lane volume ÷ the destination's total imports of that
  commodity group (all modes). It is not written when the lane's tonnage is an Atlas estimate.
- **Chokepoint commodity share** (Atlas estimate, `estimates` of `data/freight/chokepoints.json`).
  One definition, over every recorded seaborne pair of the latest year (sea and sea via a transit
  port, lanes or not, routed as in section 3) and every lane group:
  - **at least**: the customs tonnage of every recorded seaborne pair whose assumed route has to
    cross this passage, a pair of the United States by the share of each coast where its customs
    districts are known (section 3). Pairs that can use a parallel passage of similar length, pairs
    split between coasts in unknown shares, mixed sea-and-land pairs and trades that customs data do
    not record are not in it;
  - **up to**: adds the pairs, or the parts of a pair of the United States, that may cross it, or a
    parallel passage of similar length, or may load or discharge on another coast (the note names
    the largest origins);
  - both are shares of the group's seaborne tonnes, the figure of the commodity page, not of the
    routed tonnes. Where the two agree, one figure is shown. An entry is written when the "up to" figure
    that the page prints (after the PortWatch cap below) is at least 2% of the group or 1 Mt: 965
    entries over 20 passages in 2024 (Hormuz: 36 groups).
  - **What is missing**, stated in each note: the seaborne tonnage of the group that could not be
    routed, the mixed pairs that may cross the passage by sea (not counted), and the origins
    whose exports customs data do not record or record only in part (caveats), named when the
    routes to their main buyers (every buyer with 10% or more of the origin's exports in the
    reference year) cross the passage or may cross it. The page prints the tonnages of each group in
    its note, and names these origins once for the passage, each with its commodities. Where the tonnages of a cargo
    hold one that is probably counted twice (section 1), the note says so and gives the share with that cargo counted once.
  - **PortWatch cap**: IMF PortWatch estimates the cargo of all ships through a passage by vessel
    type. The groups are compared by type: tankers (crude, refined products, LNG, LPG, vegetable
    oils, ammonia, UAN, phosphoric acid), container, general cargo and ro-ro ships (steel, ferro-alloys, refined
    copper, aluminium, lead, zinc, tin and its ore, lithium, cobalt, rare earths, coffee, cocoa,
    cotton), dry bulk (the rest). Where the passage has its own counter, the published "up to"
    figure of a group is capped at PortWatch's volume of its type in the same year less the "at
    least" tonnage of the other groups of that type, and never below the group's own "at least"
    (Taiwan Strait iron ore: no cargo has to cross it, up to 65.0%, capped at PortWatch's 1,061 Mt of dry bulk
    in 2024). That subtraction is used only while the 'at least' tonnage of the type is at most 85% of
    PortWatch's volume (`PW_NEAR` in `build_freight.py`). Above that the two sides are too close
    to compare: the atlas's groups are not all the cargo these ships carry, and with the two sides this
    close the room left for each group is only the margin of the assumed ports and routes (the groups
    added in 2026 took the dry-bulk 'at least' tonnage at the Bosphorus from 88% of PortWatch's
    volume (179 against 203 Mt) to 102% (207 against 203 Mt) and at Gibraltar from 85% to 103% (394 against 384 Mt), which had emptied the 'up to' figure of every dry
    group there and removed three estimates of the fifth release). The ports read again for the twenty-third release moved these sums. In 2024 Gibraltar is at 94%. The Bosphorus (84%) and Hormuz's tankers (83%)
    are back under the subtraction (Hormuz crude oil: up to 663.1 Mt, 751 Mt without the cap). Panama's dry bulk went up, from 84% to 129%: the
    customs records of the United States load most of the soybeans, the sorghum and the wheat for China on the Gulf coast, and the canal is the shortest way from there; the grain and the soybean meal
    of Guatemala land on the Pacific. The rule is then one of two:
    - **Whole volume** (`cap_regime` "whole" in `build_freight.py`): the 'up to' figure of a group is
      capped at PortWatch's whole volume of the type in the year, never below the group's own 'at
      least', without subtracting the other groups. A group cannot exceed the whole volume of its
      ship type. In 2024 this is the rule for dry bulk at Gibraltar (94%), Lombok (90%), Makassar (93%) and Panama (129%); for tankers at the Torres Strait (99%),
      the percentage being the share of PortWatch's volume that the 'at least' tonnage makes, rounded down. It binds on four groups of 116 estimates:
      iron ore at Lombok (up to 950.3 Mt), iron ore at Makassar (up to 1,084.7 Mt) and LNG and refined products at the Torres Strait (up to 13.5 Mt). The note of such a
      figure says "capped at IMF PortWatch's estimate of the cargo of all ... ships ..., which this
      cargo cannot exceed" and does not speak of the other groups; the note of the ship type, on the passage, says the rule (a group's
      'up to' cannot exceed the whole of PortWatch's volume of these ships, N Mt) and on how many groups of the type it binds, the
      ones the interface tags.
    - **No cap** ("none"): where the 'at least' tonnage of the type is itself above PortWatch's
      volume of the year and an alert on the passage explains it. This is Suez and Bab el-Mandeb
      in 2024 (dry bulk, tankers and, at Bab el-Mandeb, general cargo): the atlas routes cargo on
      the normal itinerary while most ships avoided the Red Sea, so the figures are tonnages of
      the normal route and the year's traffic is not a ceiling for them. The note says so.
    The floor test (2% of the group or 1 Mt) uses the figure that is published.
    **The note of a ship type** is written once on the passage record (`typeNotes` of `chokepoints.json`, one object by ship type that has
    something to say: the 'at least' sum of the type, PortWatch's volume of the year and its best year, the regime of the cap, the number of groups of
    the type and of those that the cap cuts, a line `line` and its reason `n`), and not in the note of each estimate, where it had been repeated (the same
    paragraph on 31 rows at the Bosphorus, 38 at Gibraltar and 48 at Suez; the file was 882,538 bytes and was 761,877 once the EIA's quarterly rows of section 24 and the sentences on the shares counted once (check K15) were added to it; the weekly job, which rewrites its headline figures, moves the size by a few bytes). The passage page prints the line of each type above the
    list of estimates, and the reason folds; a clause that ends every line stands once under them. A type has a note where its 'at least' tonnage is above PortWatch's volume of the year, or from 85% of it. PortWatch's
    volume is an estimate made from ship movements, and the atlas's groups are not all the cargo these ships carry: where the atlas's own sum is above it, the ports,
    routes or ship types the atlas assumes probably overstate the passage (Panama, dry bulk, 2024: 77.8 against 60.1 Mt); for Suez and Bab el-Mandeb in 2024 the note quotes the atlas's Red Sea alert instead; from 85% of that volume the note says how close the sum is
    (Gibraltar, dry bulk, 2024: 94%, 364 against 384 Mt; the assumed ports or routes may overstate it). The interface tags a figure "capped at PortWatch volume" exactly where
    its note says it was capped (a figure whose cap is its own 'at least' has no 'up to' to tag). A tonnage that a note and the page both print is the same figure: the
    note is written from the figure the file stores, to three significant digits with a half rounded up (5.865 Mt is 5.87 in the headline and in the note). Both figures are
    estimates, and the note names both ("IMF PortWatch, data adapted").
  - **The yearly PortWatch volumes are the sums of PortWatch's daily values, kept in the weekly files.** For each full calendar year
    (a year with at least 365 days of data) the block `annual` of every weekly file (`data/freight/portwatch/<passage>.json`) holds the
    estimated volume by vessel type, `vol` (tanker, dry bulk, container, other, total: general cargo and ro-ro ships together are
    "other"), as the sum of the daily values to the tonne, with `mt` (its total to 0.1 Mt) and the transits. `build_portwatch.py` writes
    the block each time the weekly job has read the daily table (the table the job keeps between runs is the whole table, whether
    the run asked for one page or for all of it), so the block is rewritten every week. Everything that quotes a year's volume reads
    it from there, on every machine, with or without the daily table: the passage page ("Calendar years"), the notes and caps of the
    estimates, the K9 table of `QA.md` and the checks. There is one reading of a year's volume, so no difference at the turn of a
    year and none between a machine that holds the daily table and one that does not (Hormuz tankers 2024: 915.4 Mt; Lombok iron
    ore "up to": 950.3 Mt). Between a revision of PortWatch's table (picked up by the weekly job, which rewrites `annual.vol` and the page's "Calendar
    years") and the next yearly or full build, the notes and caps of the estimates keep the figure they were built from. For the 17 passages that carry an estimate and a PortWatch counter of their own (20 passages carry estimates; Singapore and Cape Horn
    have no counter, and the counter of the Danish Straits is the Oresund only) the yearly volume of a ship type is the cap of the "up to" figures and the reference
    of the K9 findings; the others have no cap. A weekly file without the block stops `build_freight.py`, with a message that names the file; so does a passage among those 17 whose block has no
    full year (365 days of data) for the year of the estimates, after a revision of PortWatch's table, with a message that names the passage and the year (the
    yearly job then restores the previous files and records the failure), so that no passage loses its cap without a word. The weekly means
    (`vol` at the top of the file, rounded to four decimals of Mt a day) draw the chart only. The estimates and the K9 findings record the
    volume each cap and each comparison was computed from (`typeNotes` of `chokepoints.json`, `reference` and `best` of the K9 findings of
    `pipeline/cache/trade_checks.json`): the tests compare the estimates with those, not with the weekly files, which the weekly job
    rewrites every week while the estimates are rewritten only by the yearly or the full build.
  - **An "up to" figure never reads above its cap.** The stored figure is the cap to three decimals (one decimal from 10 Mt) and the note
    prints it to three significant digits; where that second rounding would read above the cap printed beside it (a cap of 9.5046 Mt:
    9.505, printed 9.51, against "9.5 Mt"), the stored figure is lowered by a unit of its last decimal until it reads within the cap.
    One published note moves for it: iron ore at the Luzon Strait.
  - **Check K9** writes, for every passage with a counter, "at least" and "up to" by vessel type
    beside PortWatch's volume of the same year and of its best full year since 2019 (table in
    `QA.md`). A passage is flagged when "at least" is above 110% of the best year (the assumed ports
    or routes probably overstate it) or above the same year's volume. The Danish Straits are not
    compared: PortWatch counts the Oresund only. The check is a report; it never stops a build.
  - **Sunda**: the routing network sends little traffic through the Sunda Strait by itself, so its
    "at least" figure is a floor of the model (13.9 Mt of all groups in 2024: 13.0 Mt of dry bulk, 0.31
    of tankers and 0.60 of container and general cargo, against 443 Mt of all ships in PortWatch; the
    table of `QA.md` rounds each type to 0.1 Mt), not a statement about traffic; its "up to" figures carry the cargo that may
    use it.
  - **Published figures first**: where EIA publishes a flow for the passage (oil through Hormuz,
    Malacca, Suez and others), it is a key figure at the top of the page and the atlas's range is in the
    block "Atlas estimates" lower down. `QA.md`
    gives the ratio of the two for crude oil, at 7.33 barrels per tonne: 0.70 for Hormuz and Malacca
    in 2024, 1.23 for Suez and 1.37 for Bab el-Mandeb (where the atlas keeps the normal itinerary). The ratio is read from EIA's file
    (`raw/eia/INTL.txt`) when it is on the machine and kept, with the file's name and date, in `pipeline/cache/eia_barrels_per_tonne.json`,
    which the builder reads when the file is not there: these findings are the same on every machine.
  - **The EIA's quarterly flows through four passages** (Hormuz, Suez, Bab el-Mandeb, the Cape of Good Hope; the rows of `shares` of
    `data/freight/chokepoints.json` whose source is `eia-steo-security`) are the cells of Table 2 of the EIA's own "Global Energy
    Security Data", the supplement released on 16 November 2026 to the Short-Term Energy Outlook of 10 November. The page is read by
    hand with `pipeline/freight/read_eia_security.py` (the robots file first; nothing is scheduled) into
    `pipeline/cache/eia_steo_security.json`, and `build_freight.py` copies each cell into its row from that cache: no figure of these
    rows is typed, and the build stops if a cell is missing. The reader checks the whole of Tables 2 and 4 and the cache keeps only the
    cells the rows and the sentences of two events use, so that the tracked file holds no more
    of the tables than the site shows. Each of the four passages shows the quarters 2Q26 and 3Q26 of the table, the latest it holds, and the
    page tags the latest quarter of a passage "latest"; the Hormuz page also shows 4Q25, which is the atlas's own choice of the last full quarter
    before the strikes of 28 February 2026, said so in its note ("Atlas note"), not the EIA's label. The Suez row is the EIA's "Suez Canal and SUMED Pipeline", the canal and
    the pipeline together. The EIA writes that tanker tracking data for the 2026 volumes of Hormuz "are being revised frequently";
    the rows of 2026 say so. The table's source line names Vortexa tanker tracking and Panama Canal Authority data as the inputs of the
    EIA's own analysis, and the page says that the data rest on information that ships broadcast through AIS signals: the atlas
    publishes the EIA's quarterly totals through a passage, no vessel position, and the registry entry says that no page read settles
    whether these totals may be redistributed, so no download of them is offered. The same table's rows for four more passages (the
    Strait of Malacca, the Danish Straits, the Turkish Straits and the Panama Canal) and the LNG rows of Tables 3 to 5 and 7 to 10 are
    described in section 24.
  - 2024 examples: Hormuz crude oil at least 27.2% (509 Mt) and up to 35.4% (663 Mt: PortWatch's 915 Mt of tankers less the 252 Mt of the other
    tanker groups; 751 Mt without that cap, since Saudi crude for westbound buyers and Emirati crude may load outside the strait); Hormuz LPG 31.4% (32.3% in the released file: its 40.6 Mt are the same, the seaborne LPG total grows by 3.6 Mt);
    Malacca crude 31.0% to 42.5%.
  - The cargo table of a chokepoint page lists these pairs one by one (commodity, origin,
    destination, Mt), from the pairs files, with the pairs that may use the passage marked "may
    use" (one file for every passage of the catalogue, `data/freight/chokepoint-lanes/<id>.json`, with no rows for a passage that no recorded pair crosses). A pair of the United States whose
    two coasts do not cross the same passages has the tonnage of the coast that crosses, and two rows where a part has to cross the passage and another may. Such a row says of what it is a
    part ("part of 23.7 Mt", the sixth column of the file, `pair_volume_mt` in the CSV), since its link opens the page of the whole lane.
  - **The countries and the lanes of a passage.** Under the key figures, the page sums the same rows by country, every commodity of the atlas together (`web/src/lib/passageCargo.ts`): "Top
    exporters" by origin and "Top importers" by destination, in Mt, five rows each and the others behind "Show all". Two columns keep the words of the estimates: "at least" is
    the tonnage of the pairs that have to cross, "up to" adds the pairs that may. The countries are in the order of "at least", or of "up to" on a passage where less than a tenth of the
    tonnage has to cross (a strait that has a parallel one of similar length, such as Sunda or Luzon), and a passage where every pair has to cross has one column. "Main lanes" lists the largest pairs of one commodity, those that
    have to cross apart from those that may. These sums are Atlas estimates like the shares by commodity, and unlike some of these they are not capped at PortWatch's volume; the page says so.
    What the two columns mean and which exports are missing are printed once, in the block of the exporters. The other blocks of the page are folded under their titles; a passage that no
    recorded pair crosses has a short page, with its blocks open.
- **Chokepoint traffic** is IMF PortWatch's daily count of tankers, dry bulk, container, general
  cargo and ro-ro vessels, and PortWatch's estimate of the trade volume they carry (tonnes of
  cargo, not deadweight). It counts the ships whose AIS signal was received, not every ship: every count of the site is
  labelled "seen on AIS", and none is given as the whole traffic of a passage. Where many ships cross with AIS off, the passage carries a
  record of its own (`ais` in `pipeline/freight/chokepoints.json`; the Strait of Hormuz today): one sentence, printed wherever its count is
  shown (the banners, the freight market page, the list of passages, the map card, the update window and the feed), and the reason, quoted from
  the EIA's page with its date, on the page of the passage. Both are shown as weekly averages (calendar weeks starting on Monday,
  `pipeline/freight/build_portwatch.py`) and as the average of the last 28 days. These averages
  are a transformation of PortWatch's daily data ("Atlas weekly averages of IMF PortWatch daily
  counts"); the counts are aggregated, no vessel position or track is used. PortWatch counts the Oresund but not the Great Belt, so the Danish Straits series is
  labelled as Oresund only; it has no counter for the Singapore Strait or for Cape Horn, whose
  page shows the Magellan Strait counter under its own name.
- **Physical limits and alternatives of a passage** (`limits` and `alternatives` of `pipeline/freight/chokepoints.json`, copied into
  `data/freight/chokepoints.json`). Each sentence of the limits has a page and a date: the block "Physical limits" of the page lists its
  pages (`limitsSrc`), each linked at its own address and followed by the date the page carries ("published", "updated") or, for a page
  that carries none, the month it was read ("read November 2026"); the figures of an alternative's note are listed the same way under
  its box (`src`). The EIA's chokepoints page is dated by the date it gives for itself (`pageUpdated` of its registry entry, which the
  monthly release watcher compared with the page until the EIA's site refused the update jobs' client, on 22 December 2026), the 2014 Today in Energy article by its publication date, a Wikipedia article by the month it was
  read. A sentence that no page read supports is not published: the sentences of this block that the EIA's page does not hold (the
  Omani traffic separation scheme, the Suez draft and lightering, the width of Bab el-Mandeb, the daylight rule of the Bosporus) were
  removed or re-sourced to the page that does hold them, and an instruction addressed to the visitor is never a limit. A depth that a
  page gives for a channel is shown as a depth, not as a draught limit, unless the page says so. The capacities of the pipelines of the
  atlas's own layer are the layer's stated capacities (the infobox of each Wikipedia article, with the month read); the EIA's figure
  for the two Hormuz pipelines together is shown beside them, and the two are neither added nor reconciled: the note says that the capacities are each
  pipeline's stated capacity, that the EIA's figure is for the two together, and that its page cites a Middle East Economic Survey article (22 March 2024)
  and Vortexa tanker tracking for it (its endnote 9) without saying how it is derived (the EIA's page gives no capacity for either pipeline alone). The Neopanamax draft of the Panama page is the Panama Canal Authority's 15.24 m, as on the vessel pages,
  with its release of 14 June 2021; Wikipedia gives the beam and the effect of the lake. The Bab el-Mandeb block gives the widths and depths that the article gives for the two
  channels either side of Perim; the article's "two 2-mile-wide channels" for tanker traffic, which it does not tie to them, is not published. The `summary` of a passage (the block "About this passage", or a paragraph under the key figures where no recorded pair crosses the passage) says only what a page
  says: each of its sentences is kept with its page in `pipeline/tests/fixtures/chokepoint_summaries_quotations.json` and the pages are printed under it
  (`summarySrc`); a passage that no page read describes says that it is one of the 28 that IMF PortWatch counts. The passage of the page
  that each sentence of a `limits` text or of an alternative's note rests on is kept word for word, with its page, in
  `pipeline/tests/fixtures/chokepoint_limits_quotations.json`, and a test holds each figure of the text to its quotation. A sentence that
  rests on a page restates the page's fact in the atlas's own words (a Wikipedia article is under CC BY-SA 4.0: see `NOTICE.md`): a test holds that
  it shares no run of more than five words with its passage, nor with the saved page where the page is on the machine; the sentences of the EIA's
  pages, which are public domain, may stay as the page words them. The pages are read by hand each January with the Baltic figures (`docs/UPDATING.md`); no
  encyclopaedia page is watched.
- **Incremental update of the traffic**: the weekly job keeps the daily table as a working file,
  `pipeline/cache/portwatch/daily_<year>.csv.gz`, which is **not in git** (the atlas publishes only its
  own weekly averages and comparisons: NOTICE.md, "IMF PortWatch"). On GitHub the job restores it at its
  start from the newest artifact `portwatch-daily` of the same workflow (`restore_portwatch.py`; the
  artifact is uploaded after each successful update and kept 90 days) and asks the service only for
  the days after the last one stored, less 14 days that PortWatch may revise (one page of 2,000 records
  instead of 41); every 28 days it downloads the whole table again, which also picks up older revisions.
  With no usable artifact (first run, expired, older than 28 days, unreadable) the job downloads the whole
  table; when the monthly download fails it falls back to the incremental update in the same run and
  records the failure in the status file (`full_refresh_failed`). A table with fewer than 95% of the
  previous run's records, or ending earlier, is refused and the previous files are kept. The annual job
  has no table on its runner: `build_freight.py` then does not rebuild the weekly series and reads the yearly PortWatch
  volumes from the block `annual.vol` of the weekly files, as it does on every machine.
- **Port traffic** (the "Weekly port traffic" block of a port page; `data/freight/port-traffic/`,
  `pipeline/freight/portwatch_ports.py`, `pipeline/freight/fetch_portwatch_port_traffic.py`). The block draws, for a port that
  has a PortWatch port, IMF PortWatch's weekly port calls and PortWatch's estimate of the tonnes exported and imported through
  the port, by ship type (tanker, dry bulk, container, and Other, which is general cargo and ro-ro together, as on the chokepoint
  pages), under the buttons Calls, Exports and Imports; under the chart a table gives the sums of the last 52 weeks and of the
  52 weeks before them, and a CSV file offers the whole weekly series with its source and licence. The block opens on Exports
  when the exports of the last 52 weeks are at least the imports, on Imports when they are less, and on Calls when both are zero.
  - **What PortWatch says its figures are**, in the words of the text of its item "Daily_Ports_Data" (read on 25 November 2026):
    "a port call is defined when a ship enters the port boundary. Port calls with a turnaround time of less than 5 hours and no
    draft change between the current and next port are excluded to filter out vessels in transit"; and, of the tonnes, "we use the
    vessel information (length, width, draft, capacity, block coefficient) to estimate the payload (or utilization rate) of the
    vessel when entering and leaving the port boundary. The change in the vessel payload (in percentage points) multiplied by the
    vessel’s deadweight tonnage (the maximum carrying capacity) in metric tons is the resulting trade flow (either import or export)
    in metric tons." The same text warns that some of the ship signals it rests on are "entered manually and, hence, may have human
    errors", and that "ships can turn off their AIS transponder to avoid being detected"; it says that this is "mostly limited to
    fishing vessels conducting illegal fishing or oil tankers circumventing international sanctions, usually in international waters"
    and "not common for container and other cargo ships" entering a port. The atlas reads from these words that a ship which
    sends no signal at a port is not counted there, so the series of a port where ships do so reads low (the known limits of
    `PROGRESS.md` name the terminals whose series read lowest); the block prints these words of PortWatch, and the exclusion of
    short calls, under every series and corrects nothing. The tonnes are therefore PortWatch's estimates: the block says so wherever they appear ("Exports (est.)", "kt/week,
    estimate") and never labels them "Atlas estimate". They are not customs flows and not a port authority's statistic, and the
    atlas does not add them to, compare them with or reconcile them with the figure of the same port in its own tile (for
    example "Throughput"), which counts another period and another scope; that figure keeps its own source.
  - **The weekly sum** is made by the atlas from the daily rows of the table: a week runs from Monday to Sunday (the table's dates
    are UTC), is stored only when the table has all seven of its days, and the last, partial week is not stored. A week that is
    missing inside a series is empty in every array of the file, drawn as a gap and shown as a dash, never as a zero; a real zero
    is a zero. The atlas adds the ship types itself and does not use the table's own total columns, which on the rows of Port
    Hedland read when the method was designed differ from the sum of the types by a tonne or two on some days. Tonnes are stored in thousand tonnes, each value with three significant figures at
    least and never finer than a tonne (a value of 100 t or more is rounded by at most 0.5% of itself, a smaller one by at most half
    a tonne); for each port it reads in full the script prints how far the rounding moves the 52-week sums of the four types and of
    each type, and flags a port where it is over 0.5%. The "52 weeks to" sums of the table are sums of weekly values ending on the Sunday of the
    last stored week, not calendar years.
  - **Which ports have a series, and how they were paired** (`pipeline/infrastructure/portwatch_pairs.py`, which prints the pair
    of every port with `--report`). A port of the atlas has a series when its `portwatch` id names a row of the PortWatch ports
    table (`pipeline/cache/portwatch_ports.csv`) of its own country. The rule: the row is at most 15 km from the port's point and
    either has the port's UN/LOCODE (R1; the nearest row when several share it) or, where none does, has the same name once
    accents, parentheses and the words port, terminal, harbor, oil, marine, of, de and international are removed (R2; a row whose
    own name has a parenthesis is not offered). Nothing else pairs a port: a nearer row of another name is not evidence, and one
    PortWatch port serves at most one port of the atlas in this release (a choice made without the owner, listed in
    `PROGRESS.md`). Of the 304 ports, 173 have an id: the rule reproduces 154 of them (125 by UN/LOCODE, 29 by name), and the other
    19 were paired when their position was taken from the row of the ports table, so each stands at the row's own point
    (0.0 km). Of the 131 without an id, 121 have a row near them that the rule cannot pair and 10 have no PortWatch port of their
    country within 15 km; they show no block and no sentence. Of the 121, 103 are the ports added for the lanes (see **Ports of the
    lanes** below): the rule leaves them out on purpose, so they have no id. The rule is a test of plausibility, not a proof that the PortWatch
    port and the asset have the same boundary.
  - **The scope of a PortWatch port is not always the scope of the asset.** PortWatch counts a call when a ship enters "the port
    boundary" and no page read says what that boundary covers, so every series is that of PortWatch's own boundary of the port,
    which the source line of the block says is not always the asset's. The block names PortWatch's own port ("PortWatch port:
    Surigao City") wherever its name differs from the asset's, and four pairings carry a sentence typed on the asset
    (`portwatchNote` in `ports.geojson`) that claims only what a file gives: Rosario (the asset is the up-river complex, which its
    note says is far larger than the municipal port; no page read says which of the two PortWatch's port covers), Richards Bay (the
    asset is its coal terminal; no page read says whether PortWatch's port is the terminal or the whole port), Itaqui (no page
    read says whether PortWatch's port includes Vale's Ponta da Madeira terminal, which sits next to the public port the asset
    describes) and Ras Lanuf. Ras Lanuf is a known limit: the asset stands at the point of PortWatch's port "Ras Lanuf (Al
    Burayqah)", whose position is 1.1 km from the World Port Index's entry "Al Burayqah" (also called Marsa Brega) and 99.6 km
    east of its entry "Ras Lanuf", so the series is of a port that stands next to the index's Al Burayqah, not next to its Ras Lanuf; the asset is to be
    moved to Ras Lanuf's own position, and its pairing then dropped, in a later change. A port that
    PortWatch shows with few or no calls in recent weeks is drawn as PortWatch publishes it, with its date: the atlas does not say
    why, which may be the boundary or the coverage as much as the traffic.
  - **Revisions.** PortWatch revises its recent days. Each weekly run reads again the last 6 weeks of every port that has a file
    and, for a quarter of the ports in turn (the ports in a fixed order, the quarter chosen by the week number), the last 52 weeks,
    so that every port is re-read over a year once every four weeks and never all at once; older weeks are kept as published. A
    revision older than that is not seen; a deep pass that finds the older weeks of more than a tenth of the ports changed by more
    than a quarter is refused as "history revised" and the ports are read in full again by hand (`--full`, which `docs/UPDATING.md`
    describes). A port is read in full (three requests while the table holds under 3,000 days of it) when it has no file: the first
    load was made by hand in sittings of at most 15 ports (45 requests), and a weekly run fills in at most 5 ports a run.
  - **No vessel is read.** The table holds one row per port and day with counts and tonnes by ship type, published by
    PortWatch; no ship name or number, no position or track, no time finer than a day and no signal is read, stored or shown, and
    no daily row is kept in the repository, in a cache or as a workflow artifact: the published weekly files are the only state the
    weekly step reads back.
  - **Pace** (the owner's decision of 25 November 2026, in the owner's words, translated: "behave like a human, download little by little,
    move slowly on the page, one request at a time, and we will mention them"). The script asks one request at a time, with a pause
    of 8 to 14 seconds before the next (the chokepoint script's figures, read from its code; the seconds are the script's reading of
    "slowly", not the owner's figure), and waits out a quota answer of the service for the delay it names. The weekly run of the job
    also waits one such pause before its first request, because the chokepoint step before it asks the same host from another
    process. A normal weekly run asks for 25 or 26 requests and never more than 42 (not counting a request repeated after an error), which
    at that pace is a few minutes and never more than the 12 minutes after which the script stops asking. IMF PortWatch is credited on the block, in the CSV, in the registry, in `NOTICE.md` and in the
    About window; the IMF's terms, and the open points on them, are in `NOTICE.md`.
  - **Assumptions.** (1) A PortWatch port stands for the atlas port it is paired with, and the page names PortWatch's port. (2) A
    week with seven daily rows is complete. (3) The table has one row per port and day: a missing day makes its week a gap. (4) The
    recent weeks that PortWatch revises are those the weekly run reads again. (5) The rounding above does not move the 52-week sum of a
    port by more than 0.5% (the script flags a port where it does).
- **Alerts** (`pipeline/freight/build_alerts.py`, `data/freight/alerts.json`). The title, the text, the
  start, the event (or the list of events: the main one first, the banner opens each) and the passages of a banner are written by hand; the date the text was **checked
  against its source** (`checked`) is set only when someone has read the page it cites and kept the
  sentences and dates that page supports, and the banner says so ("Text checked against its source
  on ..."; a check older than 90 days is shown as such; a text that was not checked carries no date). Everything else is computed:
  for each passage, the transits and PortWatch's estimated tonnes over the last 28 days, over the same 28 days a year earlier (364 days back, the same
  weekdays) and the 2023 average scaled to 28 days (2023 is the last full year before every
  disruption listed), with the gap in per cent and the date of the last observation; these are
  arithmetic on a published series, credited to IMF PortWatch without the "Atlas estimate" mark. Before this count the banner prints the
  **oil flow** through the passage: the EIA's latest quarter and the period that the alert names by hand to compare it with (`flows` in
  `pipeline/freight/alerts.json`: the last full quarter before the strikes for Hormuz, the year 2023 for the Red Sea, the same quarter a year
  earlier for the Turkish Straits). Both are rows of the passage's published flows, never typed in the alert, and the build stops when one
  is missing. The **severity** comes from the gap of the transits seen on AIS against the 2023 average at the worst passage of
  the alert: **high** at 60% or more below, **medium** at 25% or more below, **low** otherwise (the
  thresholds are `SEVERITY_LEVELS` in `build_alerts.py`; the banner shows the word beside the count that gave it, "High" then "Ships seen on
  AIS 3% of the 2023 average", names the passage when another one decided, and keeps the whole rule behind "Details"). The **commodities** of an alert
  are those whose "at least" share of seaborne trade through one of its passages is 10% or more
  (`SHARE_MIN`), or whose "at least" tonnage is 50 Mt or more (`TONNES_MIN`; the estimates above).
  The **countries** are, for each of those commodities, the exporters and the importers that carry
  15% or more of its "at least" tonnage through the passages (`COUNTRY_MIN`), and every country with
  20 Mt or more of cargo, of any commodity, that has to cross the passages (`COUNTRY_MT_MIN`); a pair
  that crosses two passages counts once. An alert may keep an `override` with a reason taken from the
  atlas's own files: `addCountries` appends countries to the derived list (so it follows the data
  when they change). Today Iran is added to the Hormuz alert (customs data record no Iranian crude
  oil exports in 2024, caveat `crude-irn`, so the lanes cannot name the country at the centre of
  the event) and Yemen to the Red Sea alert (the coastal state at Bab el-Mandeb, named by the event).
  The derivation, and the reason of an override, are shown to the reader behind the banner's
  "Details". On a commodity page the banner adds the commodity's own estimate for the passage
  ("at least 27%, up to 35% of seaborne crude oil crossed the Strait of Hormuz in 2024", two
  significant digits, "Atlas estimate"); the estimates for the alert's other passages are behind
  "Details", with the note that the passages are on the same routes and the shares are not additive. The weekly job runs the builder after the PortWatch update and the annual job after the
  freight build. A threshold is never a reason to open an issue: the severity changes on the banner
  and the build prints the change.
- **Freight market now** (the page `#sel=board:freight-now`, opened from the row of that name under "Routes by vessel class" while the
  Freight view is open; `pipeline/freight/build_market_now.py`, `data/freight/market-now.json`). For dry bulk carriers and for tankers the page
  lists five passages each, with the vessel transits seen on AIS and IMF PortWatch's estimate of the cargo over the last four complete weeks (28 days)
  against the same four weeks a year earlier, and the change; below them it shows two indicators from the price files and five links. It
  shows no freight rate, no Baltic Exchange value and no gas carrier figure, and no world total. The digest is arithmetic on the weekly chokepoint series
  of IMF PortWatch, credited to it (source id `portwatch`, "data adapted") and not marked "Atlas estimate": the totals and the changes are sums and ratios of PortWatch's own
  published figures, not an estimate of the atlas, so they carry PortWatch's source id and the words "data adapted", as the alert banners and the status board do. The method below is the atlas's
  own, a choice made without the owner, listed in `PROGRESS.md`. The assumptions, in the order the builder applies them:
  - **Input.** Only the weekly files `data/freight/portwatch/<passage>.json` that `build_portwatch.py` writes: no network, no daily table, nothing
    under `raw/` or `pipeline/cache/`. The digest holds no name: the page takes the atlas's name of each passage from `chokepoints.json` and,
    for a passage the catalogue lacks, prints its id and no link.
  - **Weeks are taken by date, never by position.** A weekly file gives its first week (`start`, a Monday) and one value a week: the date of
    each week is rebuilt from it, and a file whose number of values does not match its dates (a week that went missing would move every later
    value by one week) is refused. A week is the calendar week from Monday to Sunday, as in the weekly series.
  - **The last complete week.** For a file it is the week that ends on the last Sunday not after the file's last day, so the partial week at the
    end is left out. `to`, the date the page prints, is the earliest of those Sundays over all the files: a series that lags dates the digest
    earlier, it does not stop it. The builder says so, in its output and in the note of its status record, when some series end later than `to`:
    how many, and the date they end on. When that date would be earlier than the stored digest's, the run is refused (see the paragraph on refusals below).
  - **The windows.** The four weeks that end on `to` (28 days, the window of the alert banners), and the same four weeks 52 weeks (364 days,
    the same weekdays) earlier, which end on `yearAgoTo`.
  - **The totals.** For a passage and a ship type the weekly means (vessels a day, which `build_portwatch.py` rounds to 0.1) times 7, summed over
    the four weeks, as whole vessels with a half rounded up; and the same on PortWatch's estimate of the cargo (Mt a day, weekly means to four
    decimals), written to three significant figures. The arithmetic is in decimals, so that a half is never decided by a binary rounding. The totals
    agree with the 28-day comparison of the alert banners (all ships) except for the rounding of the weekly means to 0.1 vessels a day;
    a test holds the gap to a bound. The change in per cent, (now - year earlier) / year earlier, is computed by the builder on these sums before any
    rounding, stored (`pct` for the transits, `mt.pct` for the cargo) to one decimal with a half rounded away from zero, and printed as it is stored: a
    figure worked out on the whole vessels or on the three-figure cargo could differ from the one worked out on the weekly files by more than the last
    digit. It is null where the year-earlier sum is zero, and −99.9 where a fall that one decimal would round to −100.0 leaves something.
  - **Which five.** The five passages with the most estimated cargo of the ship type over the 52 weeks that end with the year-earlier window
    (ranked on the sum before rounding; `rankMt` is that sum in Mt to three significant figures, so two passages can show the same figure;
    only an exact tie of the sums goes by id). They are ranked a year back so that a collapse this year does not remove the
    passage that explains the market. This is a rule of the atlas, not of PortWatch, and the page says so above each list; a
    passage that matters this year and carried little a year ago is not shown; one passage can be in both lists. Five passages, four weeks and
    52 weeks are the atlas's choices. A weekly file that starts after the first of those 52 weeks (a passage mapped lately) cannot be ranked: it is left out
    of the ranking, with a line in the builder's output, and the digest is built from the others.
  - **Counting.** A ship that crosses several passages is counted at each of them: the rows are not added, the page says so, and it has no
    world total (the weekly series hold none).
  - **Ship classes.** The description of PortWatch's chokepoint table that the atlas read (the text of the ArcGIS item "Daily_Chokepoints_Data",
    https://www.arcgis.com/sharing/rest/content/items/3da2b9ca97684916b75c4013f95d18ab?f=json, read 25 November 2026; it is the one description read, and
    other PortWatch documents may say more) says that "all the
    indicators are available by 5 main ship categories: container, dry bulk, general cargo, ro-ro and tanker". It does not say what each class holds
    and does not mention gas, LNG or LPG carriers. The page therefore says that the atlas cannot tell whether gas carriers are in PortWatch's tanker
    class, that the tanker figures may include them or not, and shows no gas carrier figure. That sentence is printed under the tanker list only when the list has rows. The atlas's own convention of comparing LNG and LPG carriers with
    the tankers of PortWatch in its passage estimates (section 4) is its assumption, not a statement of PortWatch. The cargo is what PortWatch says
    it is: "we use the vessel information (length, width, draft, capacity, block coefficient) to estimate the payload (or utilization rate) of the
    vessel when transiting through the chokepoint" (same text), an estimate and not a customs statistic.
  - **What the page prints.** Each passage has two lines, one for the transits and one for the cargo: the figure of the last four weeks, the figure of
    the same four weeks a year earlier, and the change between them. A count has thousands separators. A cargo is in Mt to three significant figures
    (up to four decimals); it reads `0 Mt` when it is zero and "under 0.05 Mt", the status board's limit, when it is above zero and under 0.05 Mt. The
    change is the one the builder stored (see the paragraph on the totals above), printed with its sign, one decimal and a true minus; the page works out
    no change, except the bound below. The cases, each with when it applies:
    - a sign and one decimal (`+12.4%`, `−13.7%`): the stored change is a number; `0.0%` when it is zero, which is no change.
    - `−99.9%`: a fall that one decimal would round to 100% while something is left in the window. The builder stores −99.9 and the page prints it as
      it is; `−100%` is printed only when the stored change is exactly −100, that is when nothing is left.
    - a dash, for the transits or the cargo: the stored change is null, which is nothing a year earlier (the year-earlier sum is zero). Its hover text says so.
    - a dash, for the cargo only: the year-earlier cargo is above zero and under 0.05 Mt, whatever was stored. A cargo that small is the length of a rounding
      error, so there is nothing to compare it with; the hover text says that the year-earlier cargo is under the bound.
    - a bound, for the cargo only ("down more than N%"): the cargo of the last four weeks is above zero and under 0.05 Mt and the year-earlier cargo is not
      under 0.05 Mt (the dashes above come first: a row with nothing a year earlier, or with both cargoes under it, prints a dash), so its figure is a bound
      and not a measure. N is the whole number of per cent below 100 x (year earlier - 0.05) / year earlier, worked out from the bound and the year-earlier
      figure the row prints (the stored change is not used: it is the change of the unrounded sums). It is the one figure the page works out.
    - every other row: the stored change as it is. The page prints no `<0.1%` (a stored change is a multiple of 0.1), no `+100%` or `0%` without a
      decimal, and does not clamp a fall to −99.9 itself.

    A digest in which a row has no stored change (`pct` or `mt.pct` missing: an older file) cannot be read as a whole, and the page prints the line for a missing
    digest (see the paragraph on refusals below). The page prints the dates of both windows, the unit words of the status board
    and the source line of IMF PortWatch with the transformation, "weekly averages of PortWatch's daily counts, times 7 and summed over the four weeks".
  - **Refusals.** The builder keeps the previous file, records the failure as `build-market-now` and ends with exit code 0, so a data job never
    fails because of it, when: a file is not the series its name says or has no estimated cargo; its lists are missing or of different lengths;
    its first week is not a Monday; a value is not a finite number, is negative or has more decimals than the weekly files carry (one for a vessel count, four for the cargo in Mt a day; the page's own check of the files says the same); a week is missing or extra (wherever the series would rank);
    fewer than five series exist, or fewer than five can be ranked (a series that does not reach back far enough is only left out of the ranking, see the paragraph on the five passages above); or `to` is earlier than the one published. The file is not rewritten when its content is the same, so a week
    without new data makes no commit. The step alerts after three failed runs in a row (a run whose update was dropped as a whole is not counted), as a weekly source does: it runs on inputs that change every week,
    and a short PortWatch week heals with the next one. The validator of the data checks the shape only (keys, five rows a type, finite numbers
    that are not negative, the two changes a number or null, two dates 364 days apart, the ranking figure not increasing) and reads no other file, so that it is never stricter than the
    builder. The step follows the alert banners in the weekly PortWatch job and comes before the digest of changes; the annual job rebuilds neither the weekly series nor this file. The digest
    has no freshness entry of its own: it follows `portwatch`, and its own date is `to`. With the file missing or unreadable the page prints
    one line, "No traffic figures are available.", and keeps the indicators and the links.
  - **The two indicators** are series of the price files shown as they are (`igrea-m` and `freight-ppi-m`, section 7), and neither is a freight
    rate. The index of global real economic activity (Federal Reserve Bank of Dallas, for dry bulk) is, in the Bank's words on its page of the
    index (https://www.dallasfed.org/research/igrea, read 25 November 2026), "derived from a panel of dollar-denominated global bulk dry cargo
    shipping rates and may be viewed as a proxy for the volume of shipping in global industrial commodity markets": a deflated, detrended measure
    of activity in percent deviation from trend, built on rates. The page cites Kilian (2009) with the correction of Kilian (2019), as the Bank does.
    The producer price index of deep-sea freight (U.S. Bureau of Labor Statistics, June 1988 = 100; the page labels it "US deep-sea carriers", as the series' basis says) measures the prices that US
    deep-sea carriers receive, not a spot rate. The value of the same month a year earlier is found by its date; the change on one year is the
    price board's own figure for the series and a deviation from a trend has none; the mark "late" is the price board's (a monthly series is late
    from the 15th of the second month after its last month). The Global Supply Chain Pressure Index is not shown: its own description says that it
    combines the Baltic Dry Index, the Harpex index and air freight costs with survey components (section 7).
  - **Links, no value.** The page links to, and shows no value of, the Baltic Exchange indices (registry `baltic`), the China Import Dry Bulk Freight Index
    and the China Import Crude Oil Tanker Freight Index of the Shanghai Shipping Exchange (`sse`) and the weekly count of grain vessels and the grain
    ocean freight rates of the USDA Agricultural Marketing Service (`usda-ams`). A link is not cited: it has no source line and no date. What the pages
    say, read on 25 November 2026. Baltic Exchange, clause 5.1 of its Terms and Conditions
    (https://www.balticexchange.com/en/site-services/terms-and-conditions.html): no part of the website or its content "may be copied or reproduced
    (except for your personal use), shared with third parties, reverse engineered, reverse assembled, or used to create any derivative work (whether in
    physical or electronic form) without the prior written consent of the Baltic"; the link is to its page of indices (https://www.balticexchange.com/en/data-services/market-information0/indices.html). Shanghai Shipping Exchange:
    the only statement read on its pages is the footer "© 2001-2026 Shanghai Shipping Exchange Institute(Prep.) All Rights Reserved." (https://en.sse.net.cn/,
    spacing normalised), which the list of indices and the two index pages (https://en.sse.net.cn/indices/cdfinew2.jsp and
    https://en.sse.net.cn/indices/ctfinew2.jsp) carry too; the home page has a block headed laws that links to a page of laws and regulations, which was not read, and no page of terms was read.
    The index pages fill their tables by script, so no value was read; both indices measure freight into China only. USDA Agricultural Marketing Service: its privacy page (https://www.ams.usda.gov/about-ams/privacy) says "Information
    presented on the AMS web site is considered public information and may be distributed or copied. Use of appropriate byline/photo/image credits is
    requested." It names the AMS web site, not the AgTransport host (agtransport.usda.gov) whose tables carry the vessel count and the rates, and those
    tables state the attribution "USDA Agricultural Marketing Service" (vessel count) and "O'Neil Commodity Consulting" (rates) and no licence field
    (https://agtransport.usda.gov/api/views/vh5k-mnyv.json and https://agtransport.usda.gov/api/views/ehs5-yac3.json). The page of the datasets
    (https://www.ams.usda.gov/services/transportation-analysis/gtr-datasets) says "These data series are aggregated from non-confidential and
    non-copyrighted sources."; it names the table of the vessel count "Weekly port region grain ocean vessel activity (number of vessels)" and says that it
    holds the "Weekly number of grain vessels loaded during the week and expected to be loaded within the next 10 days in the Gulf, PNW, and Vancouver, B.C."; and it gives "SOURCE: O'Neil Commodity Consulting" for the grain vessel rates, U.S. to Japan. The page's line for the table uses
    that name and says what it counts, Vancouver included. The atlas does not read the
    privacy sentence as covering rates credited to a private firm, and it shows neither series: the vessel count and the rates are links, to the AMS page of the datasets.
- **Events** carry `commodities`, `countries` and `assets` when their own text (title, summary,
  impact, and the names of the assets they link to) names them, by whole words (`pipeline/freight/event_links.py`
  is the rule; the tests check every event against it: "tin" is not "tinplate", "gas" is not
  "gasoline", "oil" is not "oil-fired", and a currency such as "US dollars" does not name the
  country); a linked route or passage does not name a commodity by being
  linked. An event that names no commodity has none. The events that an alert points to (`events` in
  `pipeline/freight/alerts.json`: one or several, the main one first, which gives the banner its source)
  are also shown with the alert's commodities. With a commodity chosen, the History timeline and the
  event markers of the price chart keep an event that names the commodity, or names no commodity at all
  (a shipping or market event), or belongs to an alert that covers it (`web/src/lib/events.ts`). The
  "Events" section of a page lists first the events that name the page's commodity, country or route
  (newest first, three shown, "Show all"), and on a commodity page, behind one more line, the general
  shipping and market events that name no commodity; the count in its title is of the page's own events. The event page shows the change of the atlas's price series of each linked
  commodity one and three months after the event: from the series the event names (`series`, where the
  catalogue has several markets: a European gas event reads the TTF), else the commodity's first
  daily or monthly series, with its name in the line. A monthly series gives month averages (the first
  figure is the average of the month of the event) and a figure that is the same observation as the
  first is left out; an annual series gives none. It is arithmetic on the published prices, not an
  estimate of the effect.
  Every event is written by hand from pages that were read: `src` is the page the sentences come
  from (the regulator, ministry, port or canal authority, EIA, FAO or the company where a free page
  exists, otherwise the Wikipedia article about the event), `also` lists the other pages that support
  the text, and `checked` is the day the text was read against them (all events carry it; the site
  shows it on the event page). A sentence that no page read supports is not written: an event is cut
  down to what the pages say, and a date is the one a page gives (a month where the page gives only a
  month). A traffic figure computed from the atlas's own IMF PortWatch series is marked as an atlas
  calculation. A paid service is not cited, not even at second hand. The timeline carries the energy
  episodes (price collapses, producer decisions, sanctions, embargoes and pipeline cuts), the export
  restrictions and trade measures on food, fertiliser and metals, the milestones of the freight market
  (rate indices, bankruptcies, sanctions on tanker owners, the rules of the IMO and the EU), and the
  accidents and weather that stopped a route or a mine. The links follow the rule above: the tests read
  the commodity, country and asset ids of every event back from its text.
- **What changed**: after each update `pipeline/common/changes.py` writes `data/_status/changes.json`
  (the five largest weekly moves of the daily price series, the five largest monthly moves, the five
  passages furthest from their 4-week and 365-day averages with at least 3 vessels a day, the sources
  whose data or release changed since the previous run) and `web/public/changes.atom`, the same items
  as an Atom feed. A new release of the FAO's bulk files is a later day in the `Last-Modified` header
  of one of the two (crops and livestock, fertilisers): the line names the file that moved, or both
  when both did, and an answer that gives no day announces nothing.
  A price move beyond a factor of 5 in a week or a month (`MAX_RATIO`), and a series
  that carries the same two figures as another series of another name or unit, are not published:
  the job lists them in its status (`refused`). Two runs on one day (the PortWatch job at 19:17 and
  the prices job at 21:43 on Wednesday) keep the sources that the first reported.

## 6. Country profiles

Profiles are built by `pipeline/commodities/build_profiles.py`, one file per country of the index
(`data/countries/profiles/<ISO3>.json`, loaded when its page opens). The years, year labels and world
totals of the series by year are the same for every country: they are in one file,
`data/countries/years.json`, loaded once with the first profile.

- **Every line.** A country has a line for every row it has in any table of any commodity: the main
  tables (production with refinery output, consumption, reserves, exports, imports) and every extra
  table of the commodity file. The section of an extra table is the last
  word of its key (`coke-production`, `motor-gasoline-consumption`, `fe-reserves`, `760110-exports`;
  `stocks` gives the ending stocks of USDA PSD, `nuclear-capacity` the capacity of EIA), its line is
  named from the table's title, and a customs table (CEPII BACI) gives the line the USD value of its own
  row (in billions of US dollars, three decimals from one billion and three significant digits below it, so that a line of USD 340,000 reads
  0.00034 and not 0.0). A table of part of the world (the EU member states) says so on the line, and a table of an old
  year (EIA's LPG production, 2014) prints its year. The `balance` block of a crop file is a world
  balance sheet with no country row and gives no line. Its rank and share are those of the full table,
  of the same source and year. Nothing is cut: the page shows the first eight lines of each section and
  the rest behind "Show all".
- **Order and the two largest exports.** Exports and imports are ordered by customs value (CEPII BACI,
  latest year, whatever the source and year of the tonnage on the same line; the line names both).
  The page prints two key figures. **"Largest export, all goods"** is the first heading of the basket
  below (four-digit HS, every chapter), with its share of the country's merchandise exports.
  **"Largest raw-material export"** is the largest of the export lines, among the atlas's commodities
  only. Production, consumption and reserves are ordered by share of the world total. Stocks and capacity are too, except that the LNG capacity lines of one kind stand together, the operating one before the one under construction, at the place of the operating line's share. Exports that
  customs data do not record are not estimated: the caveat the engine writes for that origin is shown
  under the exports (Iranian crude oil, for example), and the basket and both key figures say that
  their totals and shares leave those exports out.
- **Coal.** Customs codes do not separate thermal from metallurgical coal, so the value of coal is shown
  on one line, "Coal (all types)", with the customs tonnage of all coal; the thermal and metallurgical
  lines carry EIA tonnage and no value. The ports and passages of the same page, the pages of the passages and the labels of the
  routes on the map take their tonnage from the lanes, which hold all coal too, and give it the same name (`groupTitle` and
  `shareOf` of `web/src/lib/laneGroups.ts`).
- **Reserves** carry the number of years of production they equal, where reserves and production are
  lines of the same source and unit (USGS).
- **History year and trend.** Each line carries the country's series from the history files
  (`data/commodities/history`), with its rank in each year under the rules of the past-year table of the
  commodity page: a figure far out of line with the years around it is not ranked, and that year's
  world total leaves it out. With a History year, a line shows that year where its series has it and
  says so where it has none; the customs values, partners, freight and basket stay of the latest year.
- **Trade balance and partners** (arithmetic on published figures, credited to their sources). Net
  exporter or importer: exports minus imports of the same product, only where both tables share unit
  and year ("none in the table" where the country has no line on one side: a flow below the threshold
  of a customs table, 1,000 t and USD 1 million, is not in it). Customers and suppliers: the
  first three partners of the latest customs year with their shares (tonnes; declared value for gold,
  silver and platinum-group metals), from the pairs tables of the trade-flow engine, or from the
  cleaned customs frame for the groups that have no lanes; an Atlas estimate among them keeps its mark.
  Concentration is the Herfindahl index of all partner shares, from 0 to 10,000 (10,000: one partner),
  also given as the number of equal partners it corresponds to (10,000 divided by the index). Imports
  over consumption is printed only where both are lines of the same unit and year, and only against a
  consumption figure that a source publishes: the atlas's apparent consumption (steel: production plus
  imports minus exports) holds the imports already and gives no ratio. It is not the share of
  consumption that is imported (imports can be re-exported or stocked).
- **Trading or refining hub** is a derived label: exports and imports of the same product each at least
  1% of the world total, and no line for the country in a production table that lists every producing
  country (EIA, USDA PSD, FAOSTAT). USGS tables list the main producers only: no label is derived from
  them.
- **Freight** is read from the pairs tables of the engine (section 5) for the latest customs year: the
  share of the country's tonnes by mode (sea, sea through a port of another country, sea and overland
  with the split not known, overland, sea or land not known), the typical ports of its seaborne pairs with their basis (an
  Atlas assumption), and for each passage the share of its seaborne tonnes whose assumed route has to
  cross it ("at least") or may cross it ("up to"), with the routing rules of the chokepoint estimates.
  The "up to" follows the chokepoint page: where the page caps its own "up to" for that cargo at IMF
  PortWatch's count of all ships through the passage (section 5), the country's "up to" is not printed
  and only "at least" is, with a sentence that says why. A cargo too small at the passage to have a
  figure on its page is not capped, and neither are all the cargoes together: the two figures of a
  country for them are those of its line in the lists of countries of that page (section 5). A passage
  is listed, as on the chokepoint pages, when the printed figure reaches 2% of the country's seaborne
  tonnes or 1 Mt. Where the figure that is not printed would reach it, the page names the passage
  after the others, with no share, four at most: none of the crude oil of the United Arab Emirates
  has to cross Hormuz, since it can load at Fujairah, and part of it may. These shares are Atlas
  estimates.
- **All goods.** The ten largest exports and imports by value at HS4, every chapter, with their share
  of the country's total merchandise exports or imports, from `pipeline/cache/hs4_*`, written by
  `pipeline/trade/extract_hs4.py` in one pass over the latest year of the CEPII BACI archive (also run
  by the annual job after a new BACI version; it writes its four files under temporary names and renames
  them together). If the exports, imports and totals are not all of one year, the year of the customs
  frame, the basket is left out. *Names of the headings*: the atlas does not reuse the HS heading texts.
  The free list read for them, UN Comtrade's reference tables, is under UN Comtrade's "Policy on
  Comtrade Data Use" (read 23 November 2026 and again 24 November 2026), which provides the data for internal use and no re-dissemination without UNSD's permission,
  except, by its page on re-dissemination, "limited amounts of UN Comtrade data in a few tables, graphs, visualization", with the attribution "Source:
  UN Comtrade": a list of all the headings is more than that, and is not copied (the tin page prints a few figures under the same exemption). A heading is therefore named, with its code, from the six-digit
  descriptions under it in CEPII BACI's product list (Etalab Open Licence 2.0), never from one of them
  alone: one subheading gives its own words; subheadings that share their first part give that part
  with the words they all share after it ("Vehicles: transport of goods", HS 8704), or the kinds they
  list in a word or two ("Metals: platinum, palladium, rhodium, iridium", HS 7110); subheadings that
  start differently give all their first parts ("Helicopters; aeroplanes and other aircraft;
  spacecraft", HS 8802), with the words they all share in brackets. A word that a description negates
  ("other than durum") is not taken as shared. Such a name can be vague ("Vehicles" for HS 8703,
  whose subheadings share no other word). One heading has a name of the atlas's own (`HS4_LABEL`): HS 8525 is "Phones and transmission
  equipment", because the words of its subheadings ("Transmission apparatus; Television cameras") do not say that it holds the mobile phones in HS 1992, the
  nomenclature of the file: the phones for cellular networks stayed in 8525.20 until HS 2007 moved them to 8517.12 (World Customs Organization,
  [correlation tables 2002 to 2007](https://www.wcoomd.org/en/topics/nomenclature/instrument-and-tools/hs_nomenclature_previous_editions/correlation_table_2007.aspx),
  Table I, read in December 2026). The source line of the block says that the name is the atlas's and that the heading holds the phones, and the words of the
  subheadings stay in the tooltip of the row. Up to five headings of the raw-material chapters (HS 1 to 27,
  40, 41, 44, 47, 51 to 53 and 71 to 81) outside the catalogue are listed apart, each at least 5% of the
  country's exports from these chapters (countries with USD 200 million of them or more); the chapters
  hold articles too (tyres, screws, jewellery), and the block is named "Other goods of the raw-material
  chapters".
- **Companies** are listed under the country of their headquarters, with every commodity they are
  listed for. The operators of the infrastructure assets in the country are listed apart, as the
  operator field of each asset reads (it can name several owners with their shares), with their year and
  the assets that carry it; the field is not split into companies or counted as such.
- **EU.** USDA PSD gives one row for the European Union. It is an entry of the site's country list,
  "European Union (27)", region Europe, with no polygon of its own: its page lists the member states,
  each member's page links to it, and the search finds it.
- **No data.** A country of the index with no line, trade, lane or asset says what it is, in the words
  of the base map (Natural Earth: its TYPE, SOVEREIGNT and NOTE_BRK attributes; a "Country" under
  another sovereign, such as Åland, is "a country under the sovereignty of" it), and that the customs
  data have no code of their own for it.
- **"World top-10 in N commodities"** counts the catalogue commodities for which the country is in the
  top 10 of a production (with refinery output), export or import table: the same lines whose sources
  and years are printed under it. Consumption, reserves and stocks are not counted.
- **Warnings** of a commodity table (trade hubs that re-export, gross weight against contained metal)
  are repeated on the lines built from it, except a warning about one country ("The United States is
  converted...", "Kyrgyzstan: EIA raised its estimate..."), which stays on that country's line. The warning on a cargo that customs
  data probably count twice (section 1) is not repeated on a line. The page of the country has one for all its cargoes, above the
  lists, and its lines give, counted once, the tonnage and the value that are too high in them; the line of a partner has the sentence on its own pair.

## 7. Prices

- Monthly prices: World Bank Commodity Price Data (Pink Sheet), nominal USD, 1960 to the latest
  month. Two series stopped in August 2020, barley and sorghum: since the sixth release they are published to that
  month, marked closed by the builder (a monthly series that ends more than six months before the newest series of its
  source), and their pages say when they stop. Since the sixth release the price after them is the annual average of the
  World Bank's annual workbook (sheet "Annual Prices (Nominal)", `barley-a` and `sorghum-a`, nominal USD a tonne, from the year after the last
  month to the last year of the workbook): a series of its own, labelled annual, which the page's key figure shows as "annual average"
  with its year, and which the price drawer opens beside the closed monthly series (`defaultSeriesIds` in `prices.ts`: a closed series is
  never opened alone). The workbook does not say how its annual values after August 2020 are built, and the series says so. Both series have the
  same real twin, and the "Real prices" switch opens the real series on its own window (to 2025), not on the window of the monthly series. The
  IMF's monthly series of uranium, cobalt, palladium and molybdenum are loaded ("Monthly prices of the IMF", below); the IMF's codes for barley and sorghum may continue the two closed series and have not been read. Sunflower oil, which had no page, is on the
  sunflower page; the rapeseed page keeps the rapeseed oil series, and both pages say that the price is the oil's.
- Daily prices: EIA spot series (Brent, WTI, Henry Hub, New York Harbor gasoline, ULSD and heating
  oil, US Gulf jet fuel, Mont Belvieu propane, US Gulf Coast gasoline and ultra-low sulphur diesel, Los Angeles reformulated RBOB gasoline and CARB diesel). The EIA's table page of the petroleum spot prices reads "Source: Refinitiv" under
  the table and its natural gas definitions page gives "Spot Price: Refinitiv, an LSEG business." (read on 25 November 2026); no
  page read says whether these prices may be redistributed, whatever the EIA's sentence on its own publications. The atlas
  therefore credits them as "EIA (source: Refinitiv)" and offers no download of them: the files `data/prices/*-d.json` that the charts
  read are served with the site, and no button offers a CSV file or a copy of them (the owner decided on 25 November 2026 to
  keep the first eight of these series, saying where they come from: see "Decisions of the owner" in PROGRESS.md); the quotations and the
  addresses are in the registry entry `eia-spot` (terms to be confirmed). The four series of US Gulf Coast gasoline and ultra-low sulphur diesel and of Los Angeles
  reformulated RBOB gasoline and CARB diesel were first read on 2 December 2026, are read by the weekly job like the other eight, and carry the same credit and the
  same reservation: a choice made without the owner, listed in PROGRESS.md. The registry entry counts, file by file, the files whose "Contents" sheet gave a source.
  How the twelve series are made now: the days up to 15 December 2026 come from the EIA's files, last downloaded on 17 December 2026; the days after it come from
  the EIA's programmatic interface, and at each reading the interface's values replace those of the last 35 days of the series (at the first readings these
  reach back before 15 December 2026). A day that the interface carries and the files did not, before that window, is not added (between their first and last
  days the twelve series lack from 21 to 1,777 such days each, as the interface was read on 22 December 2026; those of 2026 are 3 July and 7 September, for Henry Hub and
  WTI), and a correction older than 35 days is not picked up. The reverse limit holds as well: the interface has lacked a few days that the EIA's files
  carried (up to nine a series, the latest 13 October 2025), so a later day can be missing in the same way. Every figure that the site or its feed gives
  from these series beyond the EIA's own values (a change in per cent, an average, an index to 100, a converted unit, the volatility, a seasonal pattern,
  a spread, the place of the last value in its 52-week range) is computed by the atlas and is not a figure of the EIA.
- Freight (the "Freight" family of the price drawer and the board): the atlas shows no freight rate: for none
  of the sources it has read has it established that the rates may be republished (see "Freight rates that are not stored" below). Three indicators are shown, each taken
  from its publisher and each labelled for what it is (`pipeline/prices/freight_indicators.py`):
  - US deep-sea freight services, producer price index (U.S. Bureau of Labor Statistics, series
    PCU483111483111, June 1988 = 100, not seasonally adjusted, monthly). It measures the prices US
    deep-sea carriers receive; it is not a spot rate and moves far less than the Baltic indices: +0.7%
    from May to December 2008 (256.5 to 258.2) while dry bulk rates collapsed, then a fall of 27% from
    September 2008 (284.4) to May 2009 (208.8). It is fetched from the BLS public API version 1,
    which needs no key: ten years per request and a small daily quota per address. The history is kept
    in `pipeline/cache/bls/PCU483111483111.json`; each weekly run asks for the last three years (the
    window the BLS revises; its last months are marked preliminary and the note says which) and for at
    most three older ten-year windows until every year has come from the BLS. Until then the older years
    are the values the atlas took earlier through FRED, the St. Louis Fed's copy of the same series, and
    the note of the series names those years (as the runs they are); that copy carries no preliminary
    flag, so while it holds the current year the note says that the latest months may be preliminary.
    A refused request (the quota is shared by the address) keeps the cache, is recorded as a failure of
    `bls`, and alerts after three runs like any source. The cache file is rewritten only when a value,
    a preliminary flag or the years fetched changed.
  - Index of global real economic activity (Federal Reserve Bank of Dallas; Kilian 2009, with the
    correction of Kilian 2019), monthly from 1968, in percent deviation from trend: a deflated,
    detrended index built on dollar-denominated dry bulk freight rates. Route pages of dry bulk routes
    point to it.
  - Global Supply Chain Pressure Index (Federal Reserve Bank of New York), monthly from 1998, in
    standard deviations from its average: it combines the Baltic Dry Index, the Harpex container index
    and BLS air freight costs with PMI supply-chain components. Its last months are revised.
  The board shows no change in percent for the two deviation measures (a value that crosses zero has
  none). A series that stops advancing raises the "late series" failure of its source. The Freight market now page (section 5) shows the first two
  of these three, with the value of the same month a year earlier, and says that neither is a freight rate.
- Freight rates that are not stored. The atlas stores no value of the Baltic Exchange (its terms restrict
  the copying of its content: NOTICE.md), of the Shanghai Shipping Exchange (the pages read say "All Rights
  Reserved" and state no licence) or of Clarksons, Platts, Argus and Ship & Bunker, for which it has read no
  terms that allow republication. The USDA's AgTransport table "Daily Bunker Fuel Prices" (dataset 4v3x-mj86) credits "Ship & Bunker" and has no licence field, and Ship & Bunker's
  terms are quoted in NOTICE.md: the atlas stores no value of it (see "References looked at and not used"). The USDA Agricultural Marketing Service publishes
  free grain ocean rates on its AgTransport platform: US Gulf and Pacific Northwest to Japan (dataset
  ehs5-yac3, source "O'Neil Commodity Consulting"), Brazilian ports to Shanghai and Hamburg (j6ns-hzra,
  source University of São Paulo ESALQ and USDA), Ukrainian ports to Egypt and other buyers (2n8s-739j,
  source Centre for Transport Strategies, Kyiv, and USDA), and the weekly cost indicators built on the
  same Gulf and PNW rates (8uye-ieij). None of these datasets carries a licence, and each credits a
  private firm or a foreign institute for the rates, so the atlas does not copy them: the route pages
  of `usgulf-china-grain`, `uspnw-asia-grain`, `brazil-china-soybeans` and `blacksea-egypt-wheat`
  link to them with one sentence on what they hold. The Bank of Japan's services producer price
  indices for ocean freight are not stored either: the Bank's copyright page covers its main site, and
  the API of its time-series site asks every service that uses it to notify the Bank by e-mail; the
  dry bulk and tanker route pages link to them ("Ocean freight transportation (except Ocean tankers)",
  "Ocean tankers").
  Every route page says that Baltic assessments are proprietary and links to the Baltic Exchange. The voyage calculator
  of the route pages stores no rate either: its freight and hire are typed by the visitor and are not kept (section 3). The Freight market now page
  links to the Baltic Exchange indices, to the two China import indices of the Shanghai Shipping Exchange and to the weekly count of grain vessels and the grain
  ocean freight rates of the USDA Agricultural Marketing Service, and shows no value of them; the sentences read on their pages are in section 5, under
  "Freight market now".
- Annual prices: USGS Mineral Commodity Summaries 2026, rows "Price" of the Salient Statistics
  (lithium carbonate, manganese ore CIF China, rare-earth oxides, bauxite and alumina "average unit
  value of imports, free alongside ship (f.a.s.)", cobalt, palladium, rhodium): one value a year,
  2021 to 2025, in the unit and with the basis the file states, in its own words; the last year is
  USGS's own estimate and is marked as such. The commodity page shows such a value as "annual average
  2025", with the decimals the file gives (9,000, not 9,000.00), and its change on the previous year;
  it is never presented as a current price. Since the sixth release the same file gives the prices of the metal bulks: chromite ore
  (gross weight), ferro-chromium (per pound of chromium content), No. 1 heavy melting scrap (delivered composite price), molybdenum (the price of US
  molybdic oxide, 57% molybdenum content) and the three kinds of natural graphite (flake, lump and chip, amorphous: average unit values of imports), all in the file's section
  of United States salient statistics, which the series names say ("US"). Each is attached to its page, and a note under the price button says which
  product of the page it is the price of (the ferro-alloys page: ferro-chromium and 75% ferrosilicon, no series for the other alloys). Three
  more rows of the same file, added in the sixth release, are each one product of its page and in the file's own unit: the annual unit value of elemental sulphur (US dollars per metric ton, "free on board,
  mine and (or) plant", the sulphur page), ammonia (US dollars per short ton, "free on board Gulf Coast", source Green Markets: no conversion to the metric ton; the
  urea page, whose own price is the Pink Sheet's urea) and ferrosilicon with 75% silicon (US cents per pound of silicon, source S&P Global Platts Metals Week, mean import
  prices based on monthly averages; the ferro-alloys page, after ferro-chromium). A year is marked estimated only where its own row's Notes carry the segment
  "Estimated." (2025 in all of these series): a note that quotes the estimated year of another row is not a mark. Each name and unit is that of its row (checked
  against `raw/usgs/MCS2026_Commodities_Data.csv` row by row by `test_fncg.py` G7: chromite ore, "dollars per metric ton", gross weight; ferro-chromium, "dollars per
  pound", chromium content, excluding ferrosilicon chromium; heavy melting scrap, "dollars per metric ton", delivered, Fast Markets AMM; the three graphites, import unit
  values "dollars per metric ton at foreign ports", flake, lump and chip (Sri Lanka) and amorphous; sulphur, ammonia and ferrosilicon as above). One row does not say what
  its unit is a unit of: molybdenum's reads "dollars per kilogram", names the product ("U.S. molybdic oxide (MoO3) price, 57% molybdenum content") and sits under a chapter
  header that reads "Data in metric tons, molybdenum content, unless otherwise specified". The series, its basis and the page's note give the file's words and say that the file
  does not say whether the kilogram is of the oxide or of the contained molybdenum. Monthly series of the IMF
  Primary Commodity Prices exist for uranium, cobalt, palladium and molybdenum, which are loaded ("Monthly prices of the IMF", below), and for lithium metal, electrolytic
  manganese and rare-earth carbonate, which are not: the IMF's description of lithium metal and of the carbonate names no unit of quantity, and the manganese is the metal
  and not the ore of the manganese page.
- Real prices: the annual workbook of the Pink Sheet (sheet "Annual Prices (Real)", constant 2010 US
  dollars, deflated by the Manufactures Unit Value (MUV) index, column "MUV Index"; the "Definitions"
  sheet gives the deflator). They are annual averages from 1960, shown by the "Real prices" switch of
  the price drawer for the series that have one (the Pink Sheet series, and Brent, WTI and Henry Hub
  daily through their monthly benchmark). No monthly real price is built: that would need a consumer
  price index that is not among the downloaded files. The annual workbook (downloaded from the World Bank's address listed in
  `raw/DOWNLOAD_REPORT.md`, last saved by the publisher on 3 November 2026) opens on a cover sheet that calls itself a comparison of
  the real annual prices against an earlier copy of the file and speaks of nine values that differ; the atlas reads the workbook as
  published, for the real annual prices and for the annual nominal series of barley and sorghum above, and has checked neither against another copy.
- **Decimals.** A monthly or daily price is printed with the decimals its series publishes: `dp` in `data/prices/index.json` (and in `figures.json`, which copies the
  entry) is the largest number of decimals found among the values of the series' own file, counted after rounding each value to nine places so that the noise of a
  floating-point sum (0.30000000000000004) is not a decimal, a whole number and a stored `x.0` counting none. The builder writes it each time it writes a series
  file (`decimals_of` in `pipeline/prices/build_prices.py`; `--dp-only` refreshes it in the two index files alone, from the series files, with no download and no
  series rewritten). A value is then printed with exactly `dp` decimals and grouped thousands, the price of aluminium as the source gives it, whole dollars, and not with
  the two the price format adds. `dp` is absent when the file holds more than three decimals (today the two deviation series, supply chain pressure and real economic
  activity): the series is printed as a price is, two decimals, three below 1, none from 10,000. It is absent as well from an entry the weekly job has not yet
  written it for, and the data validator checks it only when it is there: an integer from 0 to 3 equal to the count of the series' file. An annual series does not use it:
  its values mix decimals (USGS gives 9,000 and 4.5 in one file), so each is printed with the decimals of the number itself, at most six. The same rule prints the
  board, the statistics tiles, the readout and the lookup, the 52-week range, the event pages and the "Freight market now" lines. The rounding of a figure the atlas
  computes follows its legs: the average, the low and the high of a period take the decimals of their series; the difference of two series (a spread) takes the larger
  `dp` of its two legs when both have one, and a ratio, which has no leg to follow, is printed as a price. A negative number is written with the minus sign U+2212, as
  a change in per cent is.
- **Units.** The price drawer can show a series in another unit than its source's, for the series of the groups of `data/price-tools/units.json`: the six London
  Metal Exchange metals of the Pink Sheet (aluminium, copper, lead, nickel, tin, zinc) from US dollars per tonne to dollars per pound; wheat (hard red winter and soft red
  winter) and soybeans from dollars per tonne to dollars per bushel of 60 pounds; maize and sorghum, monthly and annual, per bushel of 56 pounds; barley, monthly and annual,
  per bushel of 48 pounds; cocoa, the two coffees, cotton and the three sugars from dollars per kilogram to dollars per tonne and to US cents per pound; soybean oil from
  dollars per tonne to US cents per pound; gold, silver, platinum, palladium and rhodium from dollars per troy ounce to dollars per gram; Brent, WTI, Dubai and the crude
  average from dollars per barrel to dollars per tonne; the four products of the New York Harbor and Gulf Coast daily series from dollars per gallon to dollars per barrel;
  propane from dollars per gallon to dollars per barrel and to dollars per tonne; Henry Hub, TTF and Japan LNG from dollars per million Btu to dollars per megawatt hour;
  ammonia from dollars per short ton to dollars per tonne; cobalt and ferrochromium from dollars per pound to dollars per tonne; ferrosilicon from US cents per pound to
  dollars per tonne. The file lists the series of each group by id; the number of series with an alternative is counted from it. The series of the price item that have a
  unit of a group join it (the IMF's monthly palladium price, in dollars per troy ounce, the precious metals; the IMF's monthly cobalt price, in dollars per tonne, the London
  Metal Exchange metals, to dollars per pound, as the USGS series of cobalt already have; the four EIA daily product prices of the Gulf Coast and Los Angeles, in dollars per
  gallon, the products, to dollars per barrel; the export unit value of metallurgical coal (the EIA's export price), in dollars per short ton, the group of the USGS price of ammonia, to dollars per
  tonne, a group whose own id names ammonia and whose sentence does not); these do not, each for its reason: the IMF's uranium price (dollars per pound in a description
  that does not say whether the pound is of the oxide or of the uranium in it, so that no definition turns it into a price per tonne of uranium), the IMF's molybdenum price
  (no page read quotes a roasted concentrate per pound), the USGS steel index (an index, not a price) and the USGS import unit values already listed above as not converted;
  the IMF's monthly series in dollars are in the currency switch below by its rule, not by this file. A conversion of a unit is linear: the
  value shown is the published value times a factor `k`, kept with ten significant digits, and the file changes no published figure (`data/prices` stays in the units of
  the sources). A unit change is not a change of basis: the basis of a series, on its source line, is the source's own. The file is written by `pipeline/prices/units.py`
  from `pipeline/common/constants.py` and the price index, by hand, when a constant or the unit of a series changes; it is not part of the weekly job, so that a fault in a
  file that depends on nothing which changes from week to week cannot turn the prices update red. A test holds that the file is what the script writes, the data validator
  holds its groups against the index, and no digit of a factor is typed in a builder or in the script of the site: the text of each alternative, which the window and the
  source line print, is written by the script from the factors.
  *The three kinds of factor*, each with its page and the day it was read in `pipeline/common/constants.py` (and, from there, in the file). A **definition**: the pound
  (0.45359237 kilogram, exact by the agreement of 1959: Wikipedia, "International yard and pound", which the window credits; NIST SP 811 appendix B.8 prints the pound to seven digits), the metric ton (NIST B.8, printed in boldface,
  that is exact), the short ton of 2,000 pounds (Wikipedia, "Short ton"; NIST B.8 lists the "ton, short (2000 lb)", and the window credits NIST), the troy ounce of 480 grains, 31.1034768 grams (the grain on NIST B.9; the 480 grains and the grams on Wikipedia's article "Troy weight", which the address of the troy ounce opens and which the window credits), the barrel of 42 US gallons (EIA, "Units and calculators
  explained", and NIST B.8), the kilowatt hour (3.6 million joules, printed in boldface on NIST B.8) and the British thermal unit of the international table (1,055.056 joules,
  as NIST B.8 prints it: seven digits, in a cell that is not in boldface, so that the page does not mark it exact). A **convention** of a page: the weight of a bushel, 60
  pounds of wheat and of soybeans, 56 of maize and of sorghum, 48 of barley, from the table of factors of the USDA Economic Research Service's Agricultural Handbook 697
  (June 1992, table 5, from the text saved on 23 November 2026) and, for wheat, soybeans, maize and barley, from Wikipedia's article "Bushel" (read on 2 December 2026), which
  names no sorghum, so that the 56 pounds of sorghum rests on the handbook alone. The atlas uses the exact pound and checks that the bushels per metric ton it derives
  reproduce the digits the handbook prints: 36.7437, 39.368 (printed with three decimals) and 45.9296. An **assumption**, called an "Atlas conversion" with its assumption in the
  same line, as the commodity pages call the same ratio (section 10): 7.33 barrels per tonne of crude oil, which is the atlas's median, over 1980
  to 1999, of the ratio of two EIA series for United States crude oil production, in barrels and in tonnes, applied to Brent, WTI, Dubai and the average of the three, and 11.60 barrels per tonne of liquefied petroleum gases, the atlas's median of the ratio of two EIA series for United States LPG consumption, in barrels and in tonnes,
  applied to Mont Belvieu propane alone, which is one part of that mix; with 42 gallons to the barrel, a tonne of propane is 487.2 gallons.
  *Assumptions, named as such.* The assumptions of the atlas are the two barrels-per-tonne ratios above. The weights of the bushels are conventions of the trade, from the handbook that
  the file names (no claim that every market, or every moisture, uses these weights: Wikipedia gives wheat at 13.5%, maize at 15.5% and soybeans at 13% moisture). The factor from a
  million Btu to a megawatt hour is a definition: the international table Btu (to the seven digits NIST prints) and the exact kilowatt hour give 3.412141 million Btu to the megawatt
  hour, which EIA's 3,412 Btu to the kilowatthour matches within 0.01% (3.412141 / 3.412 = 1.0000414). What the factor does not settle is the heating value: the atlas converts on the
  heating-value basis of the series and does not convert between gross and net, and EIA says that "the Btu content of fuels varies slightly from country to country because the fuels
  come from different places", so the atlas does not say that the Btu of a series and the megawatt hour of a hub are on one basis; the sentence of the Options window for the megawatt hour prints the two rows of NIST (the joules of a kilowatt hour and of a Btu), not their quotient, and says that no conversion is made between gross and net heating value. Each sentence of the window prints the factors that the pages give, each followed by the name of its source (NIST SP 811, EIA, Wikipedia or the handbook; the 100 US cents of the dollar name no page, and the two sentences of an assumption name the data they rest on), and no product or quotient of two of them: the arithmetic of the atlas stays in the factor `k`.
  *The recorded search for a ratio of barrels to tonnes of a named crude or of propane* (2 December 2026; the EIA page is the copy saved on 1 December): EIA's "Units and
  calculators explained" gives the 42 gallons of a barrel and the 3,412 Btu of a kilowatthour and no number of barrels per tonne. Wikipedia, "Barrel (unit)"
  (https://en.wikipedia.org/wiki/Barrel_(unit)): "Since different varieties of petroleum have different densities, however, there is not a single conversion between mass and
  volume.", "one tonne of crude oil might occupy 6.5 barrels (1,030 litres; 273 US gallons)" and "Overall, the conversion is usually between 6 and 8 barrels (954 and 1,270 litres;
  252 and 336 US gallons) per tonne."; Wikipedia, "Barrel of oil equivalent" (https://en.wikipedia.org/wiki/Barrel_of_oil_equivalent): "Typically 1 tonne of oil has a volume of
  1.08 to 1.19 cubic metres (6.8 to 7.5 bbl)." Neither article names a crude, and none of the three pages gives a ratio for Brent, WTI, Dubai or propane with a source of its own. The 7.33
  lies in the ranges the two articles give, and above the one figure the first gives for crude oil in general (6.5; 7.33 / 6.5 = 1.13): a price per tonne of one named crude is
  therefore uncertain by more than the digits it could show, which is why it is printed with two significant digits and labelled.
  *What is shown.* A converted price is shown with at most four significant digits, and no decimal finer than the source's last decimal allows once scaled (a price in whole
  dollars per tonne has no decimal in cents per pound beyond what its step gives); a conversion that rests on an assumption is shown with two significant digits and the
  words of its assumption on the same line. *No conversion where no sound factor exists:* refined products per tonne (the density of gasoline, diesel, heating oil and jet fuel
  differs by grade and no page read gives one for the EIA series); LNG per tonne (the energy of a tonne depends on the composition, and the atlas's LNG factor turns a tonnage into a
  volume of gas, not into an energy price); iron ore (a price per dry tonne, and the annual contract price in US cents per dry metric tonne unit, 1% of iron, cannot become a price
  per tonne without the grade); manganese ore (a price per metric tonne unit); the fertilisers and the coals in dollars per tonne (no trading convention other than the tonne is
  claimed); fish meal; rice; the vegetable oils other than soybean oil; the rare earths and the USGS molybdenum price (the file does not say what the kilogram is of: contained
  metal, oxide or alloy); the USGS import unit values of bauxite, alumina, sulphur and graphite (the value of a unit of imports, with no trading convention) and the other USGS
  annual series; the indices and the two deviation series, which are not prices; and a spread, which the browser builds from two legs.
  *In the drawer.* The Unit section of the "Options" window holds, for each charted series that has other units, a line with the published unit first and marked
  as published, then its alternatives, and under the selected one the sentence of the file that states the factor and, for a definition or a convention, its kind. A
  converted price is the published price times a constant, made in the browser when the series is loaded: the value, the unit on the chip, on the axis and on the tiles, the
  readout and the lookup, and the source line ("converted by the Atlas from" the published unit, with the sentence of the factor) all follow, and the source of a figure in
  the readout, the lookup and the statistics reads "Atlas conversion" (for an assumption, "Atlas conversion, assumption"). The percentage change, the index to 100 and the
  log scale are not changed by a conversion, which only multiplies. A sentence takes the place of the section while "Real prices" is on, which are constant 2010 dollars and not in a unit of
  the table, and when no charted series has another unit or another currency; the table of units is read when the price explorer opens, not at the first page load, and a table that
  cannot be read leaves the chart in the published units. The CSV of the drawer holds the values as published, never the converted ones, and says so. The number of decimals
  of a converted figure is the smaller of the decimals that give its significant digits (four, or two for an assumption) and the decimals the source's own step allows once
  scaled (the step of the last published decimal, times the factor; none where the series has no `dp`, and then the digits alone decide); the figure is rounded once, at the
  decimals it is printed with. The choice is in the address, `pu=<series>.<unit>` (`pu=copper-m.lb,brent-m.t`, at most three pairs, the unit being the `id` of the
  alternative in the file), and a link that names a unit a series does not have is read as the published unit.
- **Currencies.** The price drawer can show a monthly price published in US dollars in euros, Chinese yuan, Japanese yen, Indian rupees, Australian dollars or Brazilian reais,
  with the rates that the European Central Bank publishes: the euro foreign exchange reference rates (https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html),
  one row for each TARGET working day since 4 January 1999, in the file eurofxref-hist.zip. The ECB's copyright page (https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html,
  read on 1 December 2026) says: "Subject to the exception below, users of this website may make free use of the information obtained directly from it subject to the
  following conditions:" and, among them, that the ECB must be cited as the source and that a modification must be stated explicitly; the atlas does both, on each converted
  line. The rates page (read the same day) says "The reference rates are published for information purposes only. Using the rates for transaction purposes is strongly
  discouraged.": a converted price is an indication, not a quotation. *The monthly average.* The file `data/price-tools/fx-monthly.json` holds, for each of the six currencies
  that the ECB's file gives (the US dollar, in which every price is published, and the yen, yuan, rupee, Australian dollar and real; the euro is the ECB's base and has no
  array), one value for each month from January 1999: the arithmetic mean of the daily rates published in that month (a day with no rate, `N/A`, is left out), in units of the
  currency for one euro, kept to five significant digits. A month is in the file only when it is complete, that is when the ECB's file holds a rate dated in a later month: `to`
  is the month before the month of the newest rate, `asof`. The repository keeps the same means at full precision, with the number of rates behind each, in
  `pipeline/cache/fx/ecb-monthly.json`, and no copy of the ECB's file beyond the header and 65 daily rows of it that the tests read (`pipeline/tests/fixtures/eurofxref_hist_excerpt.csv`). *Why these six.* The euro is the audit's own ask and the ECB's base. For the others, the atlas's own
  commodity tables were counted as they stood on 1 December 2026: in the 102 import and export tables of the 51 commodity files of `data/commodities`, how many times a country was among the three largest importers or exporters of
  the table. China was one of the three largest importers 38 times, the United States 17, India 14, Japan 13, the EU 8 and Korea 8; Russia was one of the three largest
  exporters 14 times, the United States 14, Australia 13, Brazil 11, Canada 9 and China 7. The tables move with each monthly update of the data and the count is not made again with them;
  the three largest of each table on that day are kept in `pipeline/tests/fixtures/commodity_top3_2026_12_01.json`, and the tests hold these counts to that record. The ECB quotes the yuan, the rupee, the yen, the Australian dollar and the real, and
  has suspended its rate for the Russian rouble (its rates page, read on 1 December 2026; the last rouble rate in its file is of 1 March 2022). The Canadian dollar (9 times
  among the exporters), the Korean won (8 among the importers) and the Indonesian rupiah (7 among the importers) came next of the currencies that the ECB quotes, and each is
  one more array of the file if it is wanted. *The first month of each.* The US dollar, the yen and the Australian dollar from January 1999; the real from January 2008; the yuan from April 2005; the rupee from January 2009 (the tests read
  them in the file). *A month with no rate* is not converted: a converted series starts at the first month of its currency and stops at `to`, and nothing is interpolated or
  carried forward. *The cross rate is an assumption.* A price in US dollars becomes a price in euros by division by the month's US dollar entry, and a price in another currency by
  multiplication by that currency's entry over the US dollar entry: a quotient of two monthly means, which is not the mean of the daily quotients. On the file of 30 November
  2026 (the daily rates are not kept beyond those 65 rows, so no test holds the figure) the two differ, over every month since 1999, by at most 0.21% (the Australian dollar in October 2008; the
  yen and the real 0.11%, the rupee 0.04%, the yuan 0.02%), and a converted price is shown to four significant digits at most, so that the difference is at the last digit.
  *A converted price* is the monthly price times the monthly rate (or over it); it is not the mean of the daily prices converted day by day, and it is the atlas's modification of
  the ECB's rates, as the conversions of the drawer say. A daily series and an annual series are not converted: a monthly rate applied to the price of one day would be wrong by
  that day's move, and no rate is kept for a year. *The refusals.* The rate file is read once a month by the weekly prices job when the month comes on time, and asked for again at the next run after a run that comes before the first rate of the new month, whose download fails or whose file is refused (docs/UPDATING.md). The job refuses the ECB's file,
  and keeps the last rates, when it does not look like the file that the reader was written for: it is not a zip with `eurofxref-hist.csv`, the header lacks the date, the dollar
  or one of the other five currencies, it holds fewer than 6,500 rows (it has about 7,100), its last row (the file is newest first) is not dated 4 January 1999, its newest rate
  is older than the last one kept, a value is not a positive number, a currency has no rate in a month after its first, or a month already kept has gone or has moved by more
  than 0.5%. The last rule is an assumption: no page read says that the ECB does not revise a rate it has published, and a change that large is treated as another file. A
  refusal leaves the cache and the data file as they were, and the converted series end at the last month that has a rate. The job asks for the file only when the cache does not
  hold the month before the current one: once a month when the file already holds a rate of the new month, and again at the next weekly run when it does not (a file with no rate
  of the new month yet is not a failure: the cache stays as it is). A failure of the rates is recorded for the rates alone: the price series and the sources they come from are
  neither held back nor marked late by it. *In the drawer.* The Currency section of the "Options" window, under the units, offers US dollars as published and the
  currencies of the rate file (the buttons are the codes the file holds a rate for). A currency applies to a monthly series whose unit starts with USD/, after the unit chosen in
  the first section when there is one: a series in US cents, an index, a daily series and an annual series stay as they are, and the window names the charted series that stay.
  A converted series is trimmed to the months that have a rate: it starts at the first month of the currency (or of the series, if that is later) and stops at the last month of
  the rate file, a month with no rate is not shown, nothing is carried forward, and a series with no month that has a rate is not drawn (its chip stays, reads "no rate" and gives
  the first month of the currency in its title). The value is the published value times the month's rate, the unit is the code and the rest of the unit (EUR/t), and the digits
  follow the rule of the units: four significant digits at most, and no decimal finer than the source's last decimal scaled by the largest rate of the months shown. Each line says
  what was done: the chip's title, the source line ("EUR/t, converted by the Atlas from USD/t at the ECB's monthly average rates"), the readout and the lookup, which give the rate or
  rates of the month next to the figure ("Atlas conversion: ECB average of Oct 2026, 1 EUR = 1.1202 USD", and for another currency "1 EUR = 176.91 JPY and 1 EUR = 1.1202 USD", the
  numbers the file holds). The line under the chart ends with "rates: ECB, modified by the Atlas", and a line of the notes names the European Central Bank, says that the rates are monthly averages of the daily rates and that the atlas
  modified them. A date before the first month, or after the last month, of the converted series reads "no exchange rate before ..." or "no exchange rate after ..., the latest
  month of the ECB's average" while the published series goes on. A 12-month average is of the converted values. The "Real prices" switch turns the currency off (the real series
  are in constant 2010 dollars). The CSV is of the series as published, in US dollars, and says so. The address carries the currency as `pc=` (one of the six codes, only
  while it is applied); the rate file is read when the price explorer opens, with the table of units, not at the first page load.
- **Layout of the price drawer.** The plot is at least 240 px high on a screen of 768 px or more (the owner's choice of 29 December 2026): the box of the chart is 318 px, or
  37% of the height of the window up to 440 px, the plot is about 68 px shorter than its box, and the drawer is as tall as the lines around the chart make it, whatever the
  number of series. The switches, the units and the currency are in one window, "Options", whose button is coloured while something in it differs from how the drawer
  opens. One line under the chart names the source or sources, the period of a single series and any series that is late (`web/src/lib/priceFoot.ts`); the information icon
  beside it opens the notes: what the series of the commodity cover, the full source line of each series, the rates, the base of an index and the kinds of events. "Full height"
  gives the drawer the room from the top bar to the bottom edge; a phone has no such button, since its drawer already takes that room.
- **Analysis options.** *Log scale.* The "Log scale" switch of the price drawer draws the vertical scale, or both scales when two units are charted, on a base 10
  logarithm, so that equal steps on the axis are equal percentage changes. The axis is labelled at 1, 2 and 5 times a power of ten; when fewer than four of those fall
  in the window, at 1, 1.5, 2, 3, 5 and 7 times a power of ten; and when a window of a few per cent holds fewer than two of these, at an even step of 1, 2 or 5 times a power of ten, so that a close zoom never leaves the axis without a label. A label is written with as few decimals as it takes for no two ticks to carry the same label and for none to stand more than half a percent from its tick. The scale is padded by a factor of 1.08 above the highest and below the lowest value in view
  (the library's own log scale would round out to whole powers of ten). The switch is not available while any value of a charted series is zero or negative, and the
  rule is on the whole series, never on the window in view, so that the switch does not change when the visitor zooms; a series that is not drawn (the second deviation
  of an indexed chart, which has no axis left) is not counted. A test reads the published files to say which published series that is: today the daily WTI spot price, which went below zero, and the two deviation series (supply chain pressure and real economic activity). The ten differences of the picker's group "Spreads and ratios", which the atlas computes from two published series, are each at or below zero at some date and refuse it too; the four ratios of that group take it. The switch works
  with "Index to 100", whose rebased values are above zero when the series is. The address carries it as the flag `l` in `pf` (the flags come in the order `i`, `r`, `l`);
  a link that asks for it where it is not available is read as if it did not, and the address is not written back with it. *Unit on the axis.* Each vertical axis is
  labelled with the unit of the series drawn against it, `index (start = 100)` when the chart is indexed, and a deviation series kept on the right axis of an indexed chart
  keeps its own unit. The notes of an indexed chart name the observation each series is set to 100 at: one date when the series share it, else each series with its date. That observation is the first one in view that has a value and is not zero.
  *12-month average.* The "12-month average" switch draws, for each charted series that is monthly or daily, a dashed line in the colour of its series, on the same axis;
  it has no chip, tile, statistic or source line of its own. Monthly series: the simple mean of the 12 monthly values of the 12 consecutive calendar months ending at
  the month, a trailing window counted by the calendar, so that a month the series does not carry is a hole; a month has no average when any of its 12 values is missing,
  and the first 11 months of a series have none. Daily series: the simple mean of all the quotes dated after the day 365 days earlier and up to the day itself, drawn at the
  days that have a quote; a day has no average when that window holds fewer than 200 quotes (about 80% of the trading days of a year: the Henry Hub file has 58 to 99
  quotes a year from 1998 to 2006, see "Gaps" below, so no average is drawn there rather than a distorted one). Annual series have none: the switch is greyed when every
  charted series is annual, and when only some are, the annual ones are left without a line. Months that the source itself estimates are averaged like any other, and the
  amber bands of the chart still mark them. Nothing is interpolated: the line stops where an average is missing and starts again where the next one exists, and it is not
  drawn over a stretch of more than seven days without a quote either. The average is computed in the browser on the series as it is shown, so after a change of unit it
  is in the unit shown, and in an indexed chart it is rebased with its series (the average of rebased values is the rebased average); it is not in the CSV, which holds
  the values as published, and the date lookup does not give it. Under the cursor a second row, under the row of its series, gives its value at that date with the words
  "computed by the Atlas from" and the series' source; this is a figure of the atlas, not of the source. The address carries it as the flag `a` in `pf` (the order is `i`,
  `r`, `l`, `a`); a link that asks for it where every charted series is annual is read as if it did not. There is one window, 12 months for a monthly series and 365
  days for a daily one, because one definition reads the same on both and one dashed line per series keeps a chart of three series legible. The 50-day and 200-day
  averages of trading practice are not drawn: two windows would double the lines, and a count of days means something else on a monthly series.
  *Seasonal pattern.* The closed fold "Seasonal pattern" in the side column of the drawer shows, for the series of the focused chip over the window in view, the index
  of each calendar month against the level of its year (100 = no seasonal effect): twelve points, January first, with a line at 100. The definition: a daily series is
  first reduced to monthly means, over the months that hold at least 10 quotes (the other months are holes). For each month *t* whose first day lies in the window,
  *C(t)* = (*v*(*t*−6) / 2 + *v*(*t*−5) + ... + *v*(*t*+5) + *v*(*t*+6) / 2) / 12, the centred 2 × 12-month moving average, and *r(t)* = 100 × *v(t)* / *C(t)*.
  *C(t)* is made from the series' own months, which may lie outside the window: the window chooses which ratios are averaged, not which values are read, so that the
  months at its edges are not lost. A month is left out when one of its 13 values is missing, and when its calendar year is one of the runs of
  twelve identical monthly values that the series lists as `annual` in `data/prices/index.json` (a source that publishes one price a year); a month that is not left
  out is a usable month. The index of a calendar
  month is the mean of its *r(t)*; the twelve indices are then multiplied by 100 over their own mean, so that they average 100. At least three usable months for each
  calendar month are needed; the caption gives the number of calendar years that contributed, the first and the last. Where there is no pattern the fold says why,
  in one of five sentences, each of them true of the series or of what the window holds: "Fewer than 3 years in view" when the window holds the first day of fewer than 36 months;
  "A monthly value in view or within six months of it is at or below zero" when a monthly value (for a daily series, the mean of a month) in the window or in the six
  months on each side of it is at or below zero, because a ratio to a level has no meaning there and leaving those months out would leave an index that rests on the
  months above zero only (a daily price below zero inside a month whose mean is above zero does not stop the pattern: it is made of monthly means); "A calendar
  month has fewer than 3 usable values in view" when the window is long enough and no month is at or below zero but some calendar month has fewer than three usable
  months (the six months at each end of the window that the series does not carry, months with no value, a daily series' months with fewer than 10 quotes, and
  the runs of identical annual values are what makes a month unusable); and "Not for annual series". A deviation from a trend or an average (the two freight indicators
  of the price explorer) crosses zero and has none: the fold says "Not for a deviation from a trend or an average, which crosses zero" (the fifth sentence), by the rule that also
  withholds its volatility and the Index to 100. The
  method assumes the seasonal effect is stable over the window: over a few years one unusual year can dominate a month, and a pattern is not a forecast. An annual
  series has none. Why this and not the simpler ratio of each month to the mean of its calendar year: that ratio mixes the trend of the year into the pattern (in a
  year in which the price rises, January reads low and December high whatever the season), whereas the centred average follows the trend and leaves the season; the
  cost is that a month needs six months of the series on each side. The pattern is computed in the browser, when the fold is opened, on the series as it is shown (a
  ratio does not change with the unit; a series converted to a currency has its own months and so its own pattern); it is a figure of the atlas, with the words
  "computed by the Atlas from" and the series' source, it is not in the CSV, which holds the values as published, and the fold's state is not in the address. Like the
  12-month average it is also drawn for the daily EIA series, on screen only and never exported, under the credit those series carry.
  *Volatility.* One more tile, "Volatility", after "High" in the statistics of a single series, gives the realised volatility of the series of the chip over the window
  in view: the sample standard deviation of the log returns *r* = ln(*v(t)* / *v(t−1)*) between consecutive observations that both lie in the window, times the square
  root of 12 for a monthly series or of 252 for a daily one, times 100: a percent a year. The standard deviation is the sample one (divided by *n* − 1, with *n* the
  number of returns). The 252 trading days of a year are a convention of the atlas, not a count of days that a source records. A return is made only between two
  neighbours of the series: a missing value, a month the series does not carry, or on a daily series a stretch of more than seven days without a quote (the stretch the
  chart does not join either) is a break, and nothing is filled in. The tile prints the nearest percent, and one decimal below 10 percent ("23%", "8.4%"), under the
  words "monthly returns" or "daily returns" with the dates of the first and of the last observation used. It prints "—", and says why, for an annual series and for a
  deviation from a trend or an average (which crosses zero): "not for this series"; for a window that holds a price at or below zero, since the log return of such a
  price does not exist (the WTI spot price of 20 April 2020 is negative: every window that holds that day has no figure, and the window that starts after it has one; a month without a value, as Thai 25% rice has from February to June 2008, is a break and not a zero: no return is taken across it, and a window that holds it has a figure when it holds twelve returns or more); and for a window with fewer than 12 returns. The series is the one shown: a price converted to a unit moves by a constant, so its log returns do not
  change, but a price converted to a currency has the returns of the converted months, and its own figure. Why one figure of the window and not a rolling line: a line
  of the volatility would need a third unit, a percentage axis, on a chart that already holds two price axes; the one figure is defined in the same way for a monthly and
  for a daily series and changes with the window (a year, or the whole series). A monthly series is made of monthly averages,
  which are smoother than the daily prices they average: the figure of a monthly series and that of a daily series of the same benchmark are not the same measure. It
  describes the movement of the window, it is not a forecast. It is a figure of the atlas, computed in the browser, and it is not in the CSV, which holds the values as
  published; like the other analysis options it is also given for the daily EIA series, on screen only and never exported, under the credit those series carry.
- Price indices: the 16 indices of the sheet "Monthly Indices" (World Bank, nominal US dollars,
  2010 = 100), the natural gas index and the MUV index. The header of that sheet is spread over four
  rows, so a column is found by the text above it, never by its position, and the builder refuses a
  workbook whose index sheet does not cover the same months as the price sheet or is no longer 2010 = 100.
  `pipeline/tests/test_prices_raw.py` proves every series of `data/prices/index.json` against its raw
  file when the workbooks are on disk (column found by its header text, unit, first and last value,
  number of observations and every value; of the twelve EIA daily series, whose workbooks are no
  longer downloaded, only the unit and the days and values before 10 November 2026), and the data
  validator checks that each index averages 100
  over 2010.
- **What a price measures.** The basis note and the dates of the basis changes of every Pink Sheet
  series are read by the builder (`pipeline/prices/basis.py`) from the workbook's own "Description"
  sheet: grade, delivery term (FOB, CFR, CIF), place, and each "from <month>", "<month> to <month>",
  "beginning", "prior to" or "<month> backwards" in the text. The drawer draws a thin line at each
  change and lists them, with what they replace, under "What the price measures". The months the
  source itself marks as estimates (the last two months of Japanese LNG, the estimated months of
  South African coal) are tinted. EIA series carry the description the EIA gives with the rows of
  the series. A basis
  note holds nothing but the source's words: the atlas's earlier remarks on Brent before the
  mid-1980s and on Japanese LNG indexation were removed because no page of the source supports them.
  The breaks of a series are in date order and each one replaces what the previous one introduced.
  Where the dates of the source's own clauses overlap (only the Richards Bay coal row: "from January
  2015" against "during 2006-February 10, 2017"), the atlas keeps the clauses that do not overlap, quotes
  the others verbatim in the note and says that the source's dates overlap. The deflator of the real
  prices is quoted in the same way, typos of the source included ("Pailand").
- **Years of twelve identical monthly values.** A calendar year whose twelve monthly values are one
  and the same number is not twelve observations of a moving price: the builder lists those years
  (`annual`), the chart tints them, and the date lookup says what is observed, "1965 value, unchanged
  all year", with the year the values start to differ. The source may publish one price a year there
  or a price that was not moving (gold reads 35.00 USD/oz in every month of 1960 to 1967); the atlas does not say which. Only the
  iron ore row of the sheet says "annual contract prices", and those years are their own annual series
  (below), whose values are called "annual contract price". 244 series-years in 22
  series (260 series-years in 19 series before the iron ore split).
- **Iron ore.** The Pink Sheet column joins the Brazilian annual contract price in US cents per dmtu
  (to 2005; FOB Ponta da Madeira, Itabira mines before 1987) and the spot price in US dollars per dry
  tonne (from January 2006: 63.5% Fe to November 2008, 62% Fe CFR China after). They are two series:
  `iron-ore-m` (spot, USD/dry t, 2006 on) and `iron-ore-contract-a` (annual, US cents/dmtu, 1960 to
  2005). One month of 1965 reads 15.3 in the source against 10.2 in the eleven others; the annual
  value kept is 10.2 and the note says so.
- **Gaps.** An EIA daily file has days missing before 2007 to 2008 (Henry Hub: 58 to 99 quotes a year
  from 1998 to 2006 against about 250). The chart does not join over more than seven days without a
  quote, a lone quote is drawn as a dot, and an average over a period names how many quotes it holds
  ("only 2 of about 21 trading days") and offers the monthly average of the same benchmark. Nothing is
  interpolated. The missing days are not recovered: ALFRED vintages need a key and their republication
  terms are not confirmed.
- **Months the World Bank's workbook gives no price for.** In the sheet "Monthly Prices" of the Pink Sheet a zero is a month without a quotation: Thai 25% rice reads an error
  value ("#VALUE!") in February 2008 and 0 from March to June 2008, then 700 in July, and the annual sheet gives no value for 2008. The builder reads a zero of a price column
  of that sheet as a missing value, like an error value or the sheet's own mark for "not available": the chart draws no line over a month without a value (a monthly series
  has the rule that a daily one has over more than a week), no low, high or 12-month average takes the month in (the average needs twelve consecutive months with a value), the
  date lookup of a year averages the months that have a value and says how many of the twelve do ("partial period"), the CSV has no row for the month, and the basis of the series names the months, found in the sheet and not typed ("The World Bank's workbook gives no price for ... (... in its sheet): shown as no value."). The
  rule is for the price columns of that sheet and no other: the index columns, the daily WTI price of April 2020 and the two deviation series hold real values at or below zero.
  A test reads the published files and fails for a World Bank price series that holds a value at or below zero. The annual real series of this rice is the World
  Bank's own and has no 2008 value, as the annual workbook has none; the atlas does not compute one from the months.
- **Which series a commodity opens on.** The first series of a commodity in `data/prices/index.json`
  is the one its page, its price figure and the price drawer open on. A commodity with a daily or a
  monthly series never opens on an annual one, and `OPENS_ON` in `pipeline/prices/build_prices.py`
  names the series for every commodity that has more than one (bauxite opens on bauxite and not on
  alumina, rare earths on NdPr oxide, cobalt and molybdenum on the IMF's monthly
  series, the USGS annual series after them); a test fails for a commodity with several series and
  no entry. The commodity pages load `data/prices/figures.json` (one entry per commodity, the first
  series with its board figures) and not the whole index.
- **Price board.** For every price series the builder precomputes the last value and its date, the
  change over 1 week (daily series), 1 month, 3 months, since the last observation of the previous
  year and 1 year, and the position of the last value between the lowest and highest of the last 52
  weeks (the last 12 months for a monthly series). A reference is the last observation on or before
  the same date one week, month, quarter or year earlier (at most 7 days before it for a daily series,
  the same month for a monthly one); without one there is no figure. These are arithmetic on the
  published values, credited to their source, not Atlas estimates. The commodity pages show the last
  price and its one-year change from the same figures.
- **Spreads and ratios** are computed in the browser from two published series of the same frequency
  and unit, wherever both have a value, and are labelled as arithmetic on the two named series: Brent
  minus WTI (daily and monthly), Brent minus Dubai, European gas minus Henry Hub, Japan LNG minus
  European gas, Newcastle minus Richards Bay coal, gold to silver and platinum to gold, wheat HRW
  minus SRW and minus maize, Arabica minus Robusta, palm oil minus soybean oil, urea to maize and DAP
  to wheat. The legs' basis changes carry over (the soybean complex changed basis in January 2025).
  Crack spreads (USD per gallon against USD per barrel) and the soybean crush margin need a
  conversion factor or a yield, and are not built.
- Each series carries a note on what it measures. A series with fewer than 24 values (10 for an annual
  series, 5 for a USGS one) is rejected; a negative last price is a price (WTI, 20 April 2020).
- **Freshness.** The weekly job (Wednesday evening, with a second try on Thursday morning: EIA
  publishes the daily files on Wednesday with data to Tuesday) rejects a Pink Sheet workbook in which
  a mapped column, a description row or an index column is missing (headers are matched without their
  asterisks and spaces), and after each build records in `data/_status/updates.json` every series of the Pink Sheet, the EIA and the freight indicators
  whose last observation did not advance as fast as its cadence allows: a daily series more than 21
  days old or 120 days behind the newest of its source, a monthly series once the next month is overdue
  or 6 months behind the newest of its source. A late series is also marked "late" in the drawer and on
  the board. A series that its publisher stopped (a daily or monthly series that ends more than 6
  months, or 120 days for a daily one, behind the newest series of its own source) is marked
  `closed` by the build: it is recorded once in the status of its source (state `closed`, with its last
  period), listed as closed, hidden from the board and no longer checked; a series that is only late
  keeps raising its alert. The four series of the IMF are read by hand: the page marks each of them late once the month after its last is overdue (the monthly rule above, without its second part, which only the build applies), and no job records it. Their line under the chart says “fetched on” with the day the answers were fetched, and “no scheduled job reads it”; once late it says “late: not fetched again since” that day in place of “late: no new value yet”. In the "Data freshness" table of the About window, a source that has never succeeded and has failed fewer runs
  than its alert threshold (three for a weekly source; a run whose new data were dropped, refused by the data checks or not pushed, is not counted towards it) shows the badge "Retrying", with the note that the last check did not complete, and
  its family line says "retrying"; at the threshold the badge reads "Check failing". The annual job rebuilds the prices after a new USGS edition. On a price
  chart an event that names commodities is shown when one of them is charted, or when an alert that covers
  one points to it, and an event that names none is always shown (the rule of the timeline). `web/scripts/validate-data.mjs` checks that the series files agree with the index.
- **What a price is.** The key figure of a commodity page and the readouts of the price drawer say what a value is, in three cases. A *quote*, or an
  average of quotes (a daily spot price, a monthly average, a calendar-year average), is a price: the figure reads "Latest price", "monthly average",
  "daily spot", "calendar-year average". A *unit value* is a customs or survey value divided by a quantity (an import or export value over the tonnes
  recorded); it is not a quote, and the figure reads "Annual value <year>", "unit value, not a market price", and "annual unit value" in the drawer. A *price
  index* is an index with a base, not a price in dollars; its figure reads "Latest value" (or "Annual value <year>") and "price index, not a price in dollars". The
  series entry says which it is: its `kind` is `unit-value` or `index`, and it has none for a quote. The builder sets it by a rule, not by a list of
  names: every series of the USGS Mineral Commodity Summaries whose statistic is an "average unit value" is a unit value (the USGS import unit values of
  bauxite, alumina, the three graphites, and sulphur); any other series that is not a quote is named in `KIND_OF_ID` of `pipeline/prices/build_prices.py`,
  and the data validator refuses a `kind` on a real-price twin or on an index of the atlas. The words come from one function, `web/src/lib/priceWords.ts`, which the
  key figure and the drawer both read. A series whose own name already says "unit value" or "price index" does not repeat it in the source line of its tile.
  The classification is the atlas's reading of what each source says its series is; it is not a statement about the quality of the series. No existing
  index series is tagged: the World Bank indices, the freight indicators and the deviation series keep the word "monthly value" that they had.
- **Monthly prices of the IMF.** Four monthly series of the IMF's Primary Commodity Price System (PCPS, https://data.imf.org/en/datasets/IMF.RES:PCPS; source id `imf-pcps`, credited
  "IMF"): `imf-uranium-m` (code `PURAN`), `imf-cobalt-m` (`PCOBA`), `imf-palladium-m` (`PPALLA`) and `imf-molybdenum-m` (`PLMMODY`), world, US dollars, monthly, from January 1992
  (molybdenum from May 2010). The IMF describes them, in the words of its code list (read on 1 December 2026, https://api.imf.org/external/sdmx/3.0/structure/codelist/IMF.RES/CL_PCPS_INDICATOR/+),
  as "Uranium, NUEXCO, Restricted Price, Nuexco exchange spot, US$ per pound", "Cobalt, minimum 99.80% purity, LME spot price, USD/ton", "Palladium, LME spot price, USD/ troy
  ounce" and "Molybdenum, 57 to 63% purity contained in roasted molybdenum concentrate, LME spot price, USD/ton" (each followed by the IMF's generic sentence on the unit of the
  code); the basis of each series quotes the description "as the IMF describes it", and the names use its words ("NUEXCO restricted price", "LME spot price"), never "LME cash"
  (the USGS's word for another series) and never "spot price of uranium". The IMF's technical documentation (https://www.imf.org/-/media/files/research/commodityprices/monthly/pcps-technical-documentation.pdf,
  read on 1 December 2026) says: "Benchmark prices are obtained from various sources at high frequency and converted to monthly frequency by averaging weekly or daily values."
  and lists among the sources of its price series Argus, Refinitiv, the London Metal Exchange and Nuexco, so the note of each series says "IMF monthly average of weekly or daily
  values". The values are the IMF's, as its service gives them, and the atlas changes none: it packs them into a file, one value a month (`data/prices/imf-*.json`), from the cache
  `pipeline/cache/imf/pcps.json`, which is not served and which `pipeline/prices/imf_pcps.py` fills from saved answers. *The terms.* The IMF's terms of use for statistical data
  (https://www.imf.org/en/About/Copyright-and-Terms, read on 1 December 2026) list "Primary Commodity Prices;" among the Data and say "Users may download, extract, copy, create
  derivative works, publish, distribute, and use Data obtained from IMF Sites subject to these conditions: Distributed or reproduced Data must appear accurately with attribution
  to the IMF as the source, e.g. “Source: International Monetary Fund, Database Name, <<link to the dataset>>.”" and "If material transformation occurs, it must be stated
  explicitly along with the required source citation."; the same page says "The IMF prohibits bulk download of information by automated technology without explicit permission and
  reserves the right to terminate access to its Sites or Content.", "IMF written permission must be obtained for other uses, including: Copying or downloading IMF Content in any
  systematic way." and "For material not attributed to the IMF, users should obtain permission directly from the respective third-party copyright holder." The credit line is the
  IMF's own form: "Source: International Monetary Fund, Primary Commodity Price System (PCPS), https://data.imf.org/en/datasets/IMF.RES:PCPS" (the full line is in the About window; the registry names the publisher and the
  dataset, and the source line of a chart names "IMF Primary Commodity Price System (PCPS)"). *No scheduled request, and no download.* The page does not define "bulk" or "systematic", and the atlas does not read them for the IMF. The owner was
  asked on 1 December 2026 whether one request a month, credited, is acceptable and has not answered: a choice made without the owner, listed in `PROGRESS.md`, is that no job asks the IMF's data service for these series (no script of the repository makes a request to an IMF host; IMF PortWatch, a different service of the IMF whose data sit on another host, is read every week under the owner's decision of 25 November 2026). The current answers were fetched on 1 December 2026;
  a newer one is asked for by hand, saved, and read with `imf_pcps.py --from-file` (`docs/UPDATING.md`); the command refuses an answer of another shape, one that returns less than the cache already holds
  or one that moves a month by more than half. The four series therefore stand at the month of the answers saved on 1 December 2026, and are marked late by the page, like any
  monthly series, from the 15th of the second month after their last; nothing is recorded in the status file for them. The day they were fetched is carried by their entries of `data/prices/index.json` (`read`), from which the line under the chart, the title of a late price on the Price board, a sentence of the Data freshness tab and the publication calendar (“No scheduled job: fetched on” that day) take it. The robots files were tried on 1 December 2026 and none
  could be read: `api.imf.org/robots.txt` answered 502 four times (three attempts by one reader and one by another), `www.imf.org/robots.txt` answered 404 and, once, 429 ("Rate limit
  is exceeded"), and `data.imf.org/robots.txt` answered 404 (a page, no rules). The series are drawn with their credit and no file of them is offered, since the sentence on material
  "not attributed to the IMF" says nothing of whether the owners of the London Metal Exchange and Nuexco figures agreed, and no page read says it (the registry text ends "(terms
  to be confirmed)", which the CSV rule reads as no permission). *The cobalt unit is a reading.* The code's name says US dollars per pound ("Cobalt, US dollars per pound, Unit
  prices") and its description says "USD/ton"; the values (tens of thousands) can only be dollars per tonne, so the series says USD/t and its basis names the reading. A test
  holds it: the yearly mean of the twelve months, divided by the pounds in a tonne (`1000 / KG_PER_LB`), is within 1.5% of the USGS "LME cash" annual price of cobalt in dollars per
  pound (`usgs-cobalt-lme-a`) in every year both series cover that the USGS does not mark estimated, and a unit of dollars per pound would be more than a thousand times the USGS
  figure. The same test holds palladium (US dollars per troy ounce) within 3% of the USGS annual price (`usgs-palladium-a`), and molybdenum (dollars per tonne) within 10% of
  the USGS annual price of the oxide in dollars per kilogram once divided by a thousand (`usgs-molybdenum-a`): an order check, since a roasted concentrate and an oxide are not
  the same product. *Uranium.* The IMF's series is what its description says, a restricted price ("Uranium, NUEXCO, Restricted Price, Nuexco exchange spot"), and the note under the
  "Price history" button calls it "the Nuexco restricted price". The atlas compared it with another published series, the "Uranium industry spot price" of the Resources and Energy Quarterly of the Australian
  Government (December 2025 edition, historical data workbook, sheet 22: third-party content, not in the repository and not shown): the yearly mean of the monthly differences
  is below zero in 2022, 2023, 2024 and 2025, by 18 to 21 percent: −18.1, −21.3, −18.1 and −19.8 percent for the four years, measured by the atlas (a test, which skips where the workbook is not on the machine, holds each year between 17 and 22 percent below). The atlas does not know which of the two is the better reference and says only what each one is. *Equal months.*
  When the last two values of a series are the same number in the IMF's answer, the note of the series says so ("the last two months carry the same value in the IMF's answer"); the
  sentence is worked out by the builder from the values and goes by itself when it stops being true. *What is not loaded.* The IMF's series for lithium metal and rare-earth
  carbonate (their descriptions name no unit of quantity), for electrolytic manganese (the metal, not the ore of the manganese page), for barley and sorghum (codes that may
  continue the two closed series; not read), and its OPEC basket (an empty answer for US dollars, monthly).
- **Steel and metallurgical coal.** No free source gives a market quote of either. Looked at on 1 December 2026: the IMF's Primary Commodity Price System (its code list of
  136 indicators has no steel and no coking coal), the columns of the World Bank Pink Sheet that the atlas maps (none), the US Bureau of Labor Statistics, the USGS Mineral
  Commodity Summaries, the EIA and the Australian Government's Resources and Energy Quarterly (REQ). *Steel.* The page shows one series, the USGS's own row "Producer price index,
  steel mill products (1982=100)" of the Salient Statistics of the iron and steel chapter (statistic "Price"), annual, five values, the last marked "Estimated." by the USGS. Its
  notes name "U.S. Department of Labor, Bureau of Labor Statistics, North American Industry Classification System Code 331100 and 332100"; the basis of the series quotes them. It is a
  producer price index with a base, not a price in dollars: its `kind` is `index` (see "What a price is"), so the key figure reads "Annual value <year>" and "not a price in
  dollars", and the note under the "Price history" button says that the sources the atlas reads give no price of steel in dollars. The BLS publishes the commodity index of steel mill
  products as series WPU1017, monthly; its service answers without a key for the last three years only (the same helper that reads the deep-sea freight index, which asked for older
  years in November 2026 and was given the last three years instead). The atlas asked it once, on 2 December 2026, for the current window of that series: the service answered that
  the daily quota of requests allocated to the address had been reached (the quota is shared by everyone who uses the address), so no value of the series was read, none is held,
  and the monthly series is not shown. The atlas has therefore not compared the USGS row with WPU1017, and does not say that they are one index or two. Whether a free BLS key, which only the
  owner of the atlas can create, would give more years has not been tested. *Metallurgical coal.* The one benchmark in a free file that the atlas found is the "Premium hard coking
  coal fob East Coast Australia" series of the REQ's December 2025 historical workbook (sheet 22, monthly to November 2023, in US dollars a tonne); it is not shown. The workbook's About sheet
  licenses its material under CC BY 4.0 "with the exception of" content supplied by third parties, and the footnote of the sheet names the London Metal Exchange, the London Bullion
  Market Association, The Ux Consulting Company, the US Department of Energy, Metal Bulletin and Argus without saying which row comes from which: whether the coking coal row is third-party
  content is not stated, and the atlas does not read it as free.
  The page shows the annual export unit value of metallurgical coal of the United States, which the explorer names "Metallurgical coal, US export unit value" (series
  COAL.EXPORT_PRICE.MET-TOT-TOT.A, titled by the EIA in the file "Export price : metallurgical : total world : all terminals : annual", in dollars per short ton, from 2000
  to the last year of the file; the basis of the series quotes that title), read from the bulk file COAL.zip that the owner
  downloads by hand for the flows of the page, into the cache `pipeline/cache/metcoal_price.json` (which carries the file's own dates; the file's `copyright` field reads "None"),
  never by a scheduled job. The series' description names the Census Bureau's "Monthly Report 545" as the source of the exports and the Quarterly Coal Report as the report it
  belongs to. The page of that report (https://www.eia.gov/coal/production/quarterly/), read on 2 December 2026, does not say what the average price is; the note under its Table
  12, "Average price of U.S. metallurgical coal exports" (https://www.eia.gov/coal/production/quarterly/pdf/t12p01p1.pdf, read the same day), says: "Average price is based on the
  free alongside ship (f.a.s) value, including value for shipments of specialty coal not used as a fuel source (about 0.05 percent of all shipments)." It is the only definition
  the atlas found, and it does not say "divided by a quantity": the atlas reads the average price as a unit value, a value over a quantity (see "What a price is"), so its `kind`
  is `unit-value` and the key figure reads "Annual value <year>" and "not a market price". It is an average over everything the United States shipped as metallurgical coal, all
  destinations and terminals together, with no grade and no contract: not a quote and not a benchmark of any market. The last year is marked estimated, as the series' description
  says of the most current periods ("Note that data for the most current time periods typically represent preliminary estimates based on samples collected by the surveys." and
  "Normally all data are final by the fall following the data collection year") and as the report's page says on 2 December 2026 ("All data for 2024 and previous years are final.
  All data for 2025 and 2026 are preliminary."); the rule is the last year of the cache, so it moves with the file. The file also holds a quarterly series of the same price,
  which the atlas does not show because it has no quarterly frequency.
  The sources the atlas reads give no price of steel in dollars and no benchmark price of metallurgical coal.
- **Where a price is quoted.** The price drawer says, under the definition of a series, "Quoted at <place>" and links the place to its asset page, when the source's own
  definition of the series names a place and an asset of that name exists. The `prices` list of an asset (`data/infrastructure/*.geojson`, typed by hand as the assets are) is
  the single source: the builder copies the type, id and name of each asset that lists a series into the `at` field of the series' entry in `data/prices/index.json` at every
  build, and the drawer prints at most two places. Nothing is typed twice, and a check reads the index and the lists against each other both ways. The asset pages already list the
  series quoted at them ("Price series quoted at this place"); the line is the way back. Series with a place: WTI (Cushing), propane (Mont Belvieu), gasoline, heating oil and
  ultra-low sulphur diesel of New York Harbor (the port of New York / New Jersey), Australian and South African
  thermal coal (Newcastle, Richards Bay) and four Rotterdam prices (rapeseed oil, soybean meal, sunflower oil, palm kernel oil); a test holds, for each asset, the words of the series'
  definition that name the place. Series left without a place, read from their definitions: Henry Hub gas ("Henry Hub", a pricing point on a pipeline system that no asset of the
  atlas stands for), the Thai and Vietnamese rice prices ("f.o.b. Bangkok", "f.o.b. Hanoi": no asset of those names exists), TTF ("Netherlands Title Transfer Facility", a trading
  point with no place), the US Gulf Coast series (a coast, not a point), Los Angeles RBOB gasoline and CARB diesel (the EIA defines "Los Angeles" as the location "specified in either spot or futures contracts for delivery of a product in any port city in southern California", wider than the port of Los Angeles / Long Beach, so the atlas names no port as their place), Brent ("Europe Brent Spot Price FOB") and Dubai (no place), iron ore ("c.f.r. China"), silver ("London
  afternoon fixing") and gold (an average of daily rates), potash ("Brazil CFR granular spot price"; the source's description gives it from January 2020 and names f.o.b. Vancouver
  before) and palm oil ("Malaysia"), and the IMF, USGS, EIA coal and LME series, whose definitions name no point or a country. The audit asked for about forty places. The ports of
  Fujairah, Qingdao and Vancouver exist as assets but no series' definition names them, so no list links them; no asset of Zurich or of the warehouses of the LME exists, and the
  LME's list of warehouses was not read. No asset type, layer or marker was added for pricing points: a type for Henry Hub alone would put one more row in the legend for one dot.
- **References looked at and not used.** On 1 December 2026 the atlas read the pages below, one request at a time, to find a free price that could be added, and shows none of
  them. Each entry gives the address, what the page said and why nothing is shown. The atlas has looked at these references and has not looked at the world: no sentence here says that
  no other reference exists. *Liquefied natural gas and coal.* The spot LNG price statistics of Japan's Ministry of Economy, Trade and Industry
  (https://www.meti.go.jp/english/statistics/sho/slng/index.html): the page, the site's home page and its robots file answered HTTP 403 to a script, and so did one attempt a little
  later; the atlas stopped. Its copy in e-Stat (https://www.e-stat.go.jp/en/statistics/00550710) is titled "Spot LNG Price Statistics" and reads "Update date 2021-05-14"; that the
  series ended in March 2021 comes from a search engine's summary and not from a page of the Ministry. e-Stat's terms (https://www.e-stat.go.jp/en/terms-of-use) say "may be freely
  used, copied, publicly transmitted, translated or otherwise modified on condition that the user complies with provisions 1) to 6) below. Commercial use of Content is also
  permitted."; nothing is shown, because the series is closed and its form is one PDF a month, none of which was read. The monthly spot LNG price of JOGMEC
  (https://journal.jogmec.go.jp/oilgas/nglng-en/spotprice/index.html, with a history file in Excel): the site's policy (https://www.jogmec.go.jp/about/policy/sitepolicy.html, in
  Japanese) says, in the atlas's translation, that beyond personal non-commercial use and the quotation that copyright law allows, reproducing or reusing all or part of the site, as it
  is or modified, is prohibited ("著作権法等で認められている非営利目的の個人的な使用、引用の範囲を超え、当サイトの一部又は全部について既存のままあるいは改変して転用、複製を禁止いたします。");
  the page says "We can publish the price of the spot LNG only in the cases where there are two or more companies that imported spot LNG.", and the history file reads "not disclosed"
  for the contract-based price of many months; nothing is copied or shown. The EU LNG assessment of ACER (https://www.acer.europa.eu/gas/lng-price-assessment; the data of its Terminal
  application are offered as a CSV file): the legal notice (https://www.acer.europa.eu/legal-notice) says, in this order, "Downloading of this Licensed Material other than for personal
  use is prohibited. The republication, retransmission, reproduction or other use of this Licensed Material is prohibited." and "Information and documents made available on the Agency's
  webpages are public and may be reproduced and/or distributed, totally or in part, irrespective of the means and/or the formats used, for non-commercial and commercial purposes,
  provided that the Agency is always acknowledged as the source of the material."; the Terminal's own robots file answered 503 twice and no terms page of the Terminal was read; nothing
  is shown, and the question is open. Indonesia's coal reference price (HBA): the ministry's page of reference prices (https://www.minerba.esdm.go.id/harga_acuan) showed only a
  maintenance notice ("SISTEM SEDANG DALAM PERBAIKAN"); each period is announced in the prose of a news item on https://www.esdm.go.id, with no table and no licence statement (the
  footer of the page reads "Hak Cipta © 2026 Kementerian Energi dan Sumber Daya Mineral"); nothing is shown. The EIA's NYMEX futures (https://www.eia.gov/dnav/pet/pet_pri_fut_s1_d.htm):
  the title of the page reads "NYMEX Futures Prices (Futures prices after April 5, 2024, are not available)", and the page of natural gas futures says the same; no series.
  *Refined products and bunker fuel.* The European Commission's Weekly Oil Bulletin (https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en): "the European Commission's
  Oil Bulletin presents weekly consumer prices for petroleum products in EU countries.", so the prices are those of consumers (its files give them by member state, with and without taxes)
  and not the price of a cargo; its history file ("Price developments 2005 onwards (xlsx)") was never read, only its header was asked for, so its sheets, units and gaps are unknown to the atlas. The Commission's
  legal notice (https://commission.europa.eu/legal-notice_en) says "Unless otherwise indicated (e.g. in individual copyright notices), content owned by the EU on this website is licensed
  under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence. This means that reuse is allowed, provided appropriate credit is given and changes are indicated." and "To
  use or reproduce content that is not owned by the EU, you may need to seek permission directly from the rightholders."; whether the national data that the Bulletin collects are owned by
  the EU is not stated; nothing is shown. The USDA's "Daily Bunker Fuel Prices" (https://agtransport.usda.gov/api/views/4v3x-mj86.json): the dataset credits "Ship & Bunker" and has no
  licence field, and Ship & Bunker's terms (https://shipandbunker.com/terms, quoted in NOTICE.md) say "Big Ranch retains all rights to the Content and the Content may not be reproduced,
  transmitted or distributed without the prior written consent of Big Ranch."; a series would be a reproduction, so the atlas stores no value of it (see also "Freight rates that are not
  stored"). *Crude oil.* The OPEC Reference Basket (https://www.opec.org/basket-price.html) answered HTTP 403 twice, with the page of a protection service ("Attention Required!"); the
  atlas stopped, and the IMF's code for the basket (`POPEC`) returns no data for US dollars, monthly. Urals: the site of the Ministry of Economic Development of Russia (economy.gov.ru)
  reset the connection twice, and that of the Ministry of Finance (minfin.gov.ru) answered HTTP 503 with a notice that access to the site was temporarily restricted; the atlas stopped.
  The Japan Crude Cocktail and the ten-day prices of China's National Bureau of Statistics were not reached. The Indian basket of the Petroleum Planning and Analysis Cell
  (https://ppac.gov.in/prices/international-prices-of-crude-oil): its button "Download Historical Report" opens a sign-in, and the history is behind it; its terms
  (https://ppac.gov.in/terms-conditions) say "Material featured on this website may be reproduced free of charge."; not shown, since the history cannot be read without signing in.
  Western Canadian Select (https://economicdashboard.alberta.ca/OilPrice, whose data an open interface serves as JSON): the disclaimer of the Government of Alberta
  (https://www.alberta.ca/disclaimer/) says "Unless indicated otherwise, this website (and materials on it) may be copied and distributed for non-commercial use without charge or
  further permission" and "This website (and materials on it) may not be copied and/or distributed for commercial purposes without prior written permission"; the Open Government Licence
  - Alberta (https://open.alberta.ca/licence) "grants you a worldwide, royalty-free, perpetual, non-exclusive licence to use the Information, including for commercial purposes", but it
  applies to an older dataset of the province (https://open.alberta.ca/opendata/energy-prices) and the pages read do not say that it covers the dashboard's interface; the atlas
  publishes its own derived figures under CC BY 4.0, which allows commercial reuse, and a source that allows non-commercial copying only does not fit it, so the series is not shown and the
  question is open. *Third-party series in a free workbook.* The Resources and Energy Quarterly of the Australian Government (December 2025 historical workbook, downloaded by hand):
  its premium hard coking coal series ends in November 2023 (monthly, sheet 22), the About sheet licenses the publication under CC BY 4.0 "with the exception of" content supplied by
  third parties, and the sheet's footnote names its sources without saying which row is whose (see "Steel and metallurgical coal"); the workbook also holds a uranium industry spot price
  and other series of the same kind. The atlas does not read any of them as free, and none is shown; the question is open. *The IMF's other codes.* Lithium metal and rare-earth carbonate
  (the code list's descriptions name no unit of quantity) and electrolytic manganese (the metal, not the ore of the manganese page) are not loaded (see "Monthly prices of the IMF"); and
  the IMF's robots files could not be read on 1 December 2026: `api.imf.org` answered 502 four times, `www.imf.org` 404 and, once, 429, and `data.imf.org` 404.
- **Long histories.** The longest histories the atlas holds are the World Bank's monthly series (from 1960) and the EIA's daily series (from 1986). For a longer history of annual
  unit values the atlas looked at three datasets on 1 December 2026, and could read none by script. *USGS Data Series 140*, "Historical statistics for mineral and material commodities in
  the United States": its publication record (https://pubs.usgs.gov/pubs-services/publication/ds140) says "The database contains information on approximately 90 mineral commodities,
  including production, imports, exports, and stocks; reported and apparent consumption; and unit value (the real and nominal price in U.S. dollars of a metric ton of apparent
  consumption). For many of the commodities, data are reported as far back as 1900."; the pages that carry the files
  (https://www.usgs.gov/centers/nmic/historical-statistics-mineral-and-material-commodities-united-states: its robots file, the page and one file) answered HTTP 403 to a script, and
  again on one retry, two searches of ScienceBase's catalogue returned no item, and the item address that a search engine gave answered "Item not found". The terms of the files were not
  read, and a unit value of apparent consumption is not a market price. *D. Jacks's dataset of long commodity price series*, listed by search engines as "From Boom to Bust": the address they give for the author's page
  (https://www.sfu.ca/~djacks/data/boombust/index.html) answered HTTP 404 to a script, the openICPSR project page answered 403 and the Princeton catalogue showed a check for automated clients; no terms were read. *USDA NASS Quick Stats*: its
  robots file (https://quickstats.nass.usda.gov/robots.txt) reads "User-agent: *" and "Disallow: /", and its documentation page says "To use the Quick Stats API, you must first agree to
  the NASS Terms of Service and obtain an API key"; that page was requested in the same command as the robots file, and nothing more of the host was read. *What a person would
  do by hand,* if a century of annual unit values is wanted for the commodities that have no market series (nothing of it is built, and nothing in the atlas depends on it): open the
  page of Data Series 140 above in a browser, download the workbook of each commodity it lists that the atlas lacks a price for (the list itself could not be read by the atlas), read
  the page's own sentence on the reuse of the files, put the files in a folder of `raw/usgs/` and send the sentence back. A package could then write a reader from a real file (a reader
  cannot be designed from a file nobody here has opened) and build annual series labelled "unit value of apparent consumption", with the `kind` `unit-value`, and a registry entry whose
  licence text is the sentence sent back.
- Baltic Exchange freight indices are proprietary and are not shown.

## 8. Discrepancies

When sources disagree (for example USGS and EIA, or USDA PSD and customs data), the official or
primary source is shown and the difference is noted in the commodity file's `discrepancies` field.
For the limits of a port, the page cited and the World Port Index are both shown, each under its own source, and the
two measures are named (section 11).

## 9. Licences of derived figures

Figures computed by the atlas (source id `atlas`) are released under CC BY 4.0; the third-party
datasets they are computed from keep their own licences, and material adapted from Wikipedia is CC BY-SA 4.0.
See `NOTICE.md`.

- The rows of the gateway, transit-port, draught and mode tables that cite a Wikipedia article
  (`pipeline/freight/gateways/*.py`, `vessel_rules.py`, `modes.py`) are adapted from Wikipedia and are
  CC BY-SA 4.0; each keeps the article's URL, which the lane files publish beside the port, and
  `NOTICE.md` lists the articles.
- Figures compared with or capped by IMF PortWatch (the chokepoint shares and check K9) carry
  "IMF PortWatch, data adapted" and stay subject to the IMF's terms.
- The weekly port traffic sums (section 5) are PortWatch's figures added into weeks and keep the source id
  `portwatch-port-traffic`, as the chokepoint weekly averages keep `portwatch`, not `atlas`: they carry "IMF PortWatch
  (IMF and University of Oxford), data adapted", are never labelled "Atlas estimate" and stay subject to the IMF's terms.
- A few coordinates of the infrastructure layer come from OpenStreetMap (ODbL 1.0, "© OpenStreetMap
  contributors"); `NOTICE.md` lists them.

## 10. Commodity pages: units, conversions and estimates

Built by `pipeline/commodities/build_commodities.py`. Each table keeps the unit and basis of its
source; where the atlas converts a figure or estimates it, the figure says so.

- **Atlas conversions**, printed in brackets beside a headline figure with their factor (source id
  `atlas`), each factor written as it is used, so that every converted figure reproduces from it:
  - crude oil, **7.33 barrels per tonne**: the ratio of EIA's own series for United States crude
    production in thousand barrels a day and in thousand metric tons (1980 to 1999); other grades
    and other countries differ;
  - LNG, **1.36 bcm of gas per Mt of LNG** (48.03 bcf, Natural Resources Canada's conversion factors
    for North American energy information, 2025; it assumes a typical LNG composition);
  - potash, **0.6318 t of K2O per tonne of potassium chloride** (the K2O content of pure potassium
    chloride, from molar masses): USGS production in K2O is converted to potassium chloride so that it
    reads beside trade, which is potassium chloride (HS 310420), and the K2O figures as published
    follow it; real products hold less K2O, so their weight is somewhat higher;
  - lithium, **5.323 t of lithium carbonate equivalent per tonne of lithium** (from the abridged
    standard atomic weights of CIAAW);
  - uranium, **1 t of uranium = 1.1792 t of U3O8 = 2,600 lb of U3O8** (from the abridged standard atomic
    weights of uranium and oxygen, CIAAW, and the definition of the pound): the headline mine production
    carries million pounds of U3O8, the unit of the uranium market. Trade is gross weight of ores and
    compounds, which cannot be converted to contained uranium, so the trade tables carry no second unit;
  - LPG, **11.60 barrels per tonne**: the ratio of EIA's own series for United States LPG consumption in
    thousand barrels a day and in thousand metric tons, the same in every year from 1980 to 2019; the
    headline consumption carries kb/d in brackets. Prices are in USD per US gallon: at 42 US gallons per
    barrel (EIA, units and calculators) one tonne is 487 gallons, which the page note gives.
  - every constant behind these factors (the pound, the short ton, the troy ounce, the foot and the
    nautical mile, the atomic weights, the gallons in a barrel, the bcf per Mt of LNG, the PSD bag and bale,
    the Earth radius, the metric ton, the British thermal unit and the kilowatt hour, the three bushel weights
    and the bushels per metric ton the handbook prints for them) is read from `pipeline/common/constants.py`, which gives for each its value, what it
    is, the page it was read on and the date; a test checks that every entry has a page and a date and that
    no builder types one of the values. The two barrels-per-tonne ratios are not constants of nature: they
    are read in EIA's own data and the module says which series. The price drawer reads the units it offers in
    `data/price-tools/units.json`, which `pipeline/prices/units.py` writes from these constants (section 7, "Units"). The 7.33 that the commodity pages
    print as an "Atlas conversion" of a quantity of crude oil is the same ratio the price drawer applies to the price of one named crude, and it keeps the same words there, with
    its assumption in the line: for a quantity it is an arithmetic conversion of a published figure, and for the price of Brent, WTI or Dubai a United States ratio is applied to another grade.
- **Rounding**: the data keep full precision; a figure the atlas estimated or converted is
  published with three significant digits, and an estimated figure is shown with two at display
  (section 1).
  An Atlas conversion of a quantity keeps three significant digits; a converted price in the price drawer is shown with four where the factor is a definition or a convention of
  a page, and with two where it rests on an assumption, because the drawer prints the series it converts with the decimals its source publishes (up to six digits), and a figure
  converted to three digits would be coarser than the line it stands under.
- **Natural gas** is ranked on EIA's dry natural gas exports and imports in bcm (pipeline and LNG
  together), not on customs tonnes, which are unreliable for pipeline gas.
- **LNG**: the headline world total is the industry's (GIIGNL annual report, 2026 edition: world LNG
  trade 428 Mt in 2025 and 406 Mt in 2024; IGU World LNG Report, 2026 edition: 437.0 Mt in 2025), with
  publisher and year beside it. The two reports forbid reproducing their tables (GIIGNL: "Reproduction of the contents of this publication in any
  manner whatsoever is prohibited without prior consent of the copyright owners"; IGU: "No part of this publication may be reproduced [...]
  without the prior permission of the copyright owner"; the registry quotes both): their country tables are not copied. The exporters are ranked on
  GIIGNL's figures of 2025, cited as facts: the ten largest (the United States 109.1 Mt, Qatar 80.5, Australia 78.8, Russia 30.7, Malaysia 27.3, Indonesia 15.9,
  Nigeria 14.2, Oman 11.5, Algeria 9.4, Papua New Guinea 8.7) and the world total, 427.9 Mt, which the shares are of. They were read by hand, twice and apart, in
  December 2026 on page 11 of the PDF (`GIIGNL_EXPORTERS` in `build_commodities.py`), and measure the LNG received by importing markets, by country of origin; Russia
  is the atlas's sum of the report's two columns (20.9 and 9.8 Mt). No other row is copied: what the total has beyond the ten is the row "Countries not listed"
  (`partial`). The customs table of the exporters is folded under the ranking, as "Exporters (customs data)"; the series by year, the map, the lanes and the country
  pages keep the customs data, with their source and year, and the country profiles leave GIIGNL's figures out. The static page prints none of GIIGNL's figures,
  whose terms state no permission ("Which figures a static page prints"), and lists the customs table under the same title. Two tables beside the
  customs tables give the exports of the two exporters whose own statistics are open, with the customs figure of each in its note: Australia, 81.24 Mt in
  2024 (Australian Government, Resources and Energy Quarterly, December 2025, table 41, CC BY 4.0, the department's estimate), and the United States,
  90.9 Mt (EIA's 4,367 bcf, converted at 48.03 bcf per Mt, an Atlas conversion), against 78.7 Mt and 73.3 Mt in the customs data; and Australia's
  five principal markets of the workbook (China 26.74, Japan 25.52, South Korea 11.57, Taiwan 8.07, India 0.12 Mt) beside the customs figure of each
  pair. It is a cross-check, not a ranking, and the customs tables stay as they are: no other exporter's own statistics are loaded. The workbook is
  downloaded by hand (no scheduled job fetches it): a newer edition put in `raw/australia/disr-req` and `pipeline/trade/aus_req_lng.py` run again
  refresh the small cache, and the page says the edition it reads. The customs tables of the exporters and the importers (371.32 Mt in 2024) are below
  the industry totals because customs data miss the cargoes of some countries, so they are shown
  as an order, with no rank (`norank`); the country profiles print no rank for them either.
- **Precious metals** (gold, silver, platinum-group metals): trade is shown in fine-metal equivalent,
  an Atlas estimate: declared value ÷ the year's average price (World Bank Pink Sheet; gold
  2,388 USD per troy ounce in 2024, at 31.1034768 g per ounce), never above the customs gross weight,
  which each row's note gives. A flow whose estimate is above it is capped there (`cap: true`): its
  figure is the customs gross weight, printed as customs publish it, not rounded to two digits. Platinum-group metals are valued at the platinum price, so a flow
  rich in palladium or rhodium is overstated or understated. These groups get no transport mode.
- **Copper concentrate**: Chilean rows re-estimated at Peru's unit value (cleaning rule 8, section 1).
- **Spodumene concentrate** has no customs code of its own. It is read from HS 253090 ("mineral
  substances not elsewhere specified"), keeping only the rows to China from Australia, Zimbabwe and
  Brazil, the exporters for which a page read says that they ship lithium concentrate to China:
  30% of the code's tonnage and 67% of its value in 2024 (5.04 Mt). It is labelled an Atlas estimate,
  shown in its own table and not added to the lithium chemicals tables. Its lanes, lane file and
  pairs file carry the source id `atlas` and the method in their note (`EST_GROUP` in
  `build_lanes.py`). Its history starts in 2021: the Australian Bureau of Statistics created the
  national subheading 25309011 "Lithium concentrates" in January 2021, and no page read says what
  the code held from these exporters before, so the years 2005–2020 are published as null points
  (flag `nodata`, with the note; `FIRST_YEAR`), and the route Western Australia – China spodumene
  starts its history in 2021 too. Its ports are rows of `gateways/coasts.py` whose pages name the
  cargo at the port: Bunbury (Greenbushes technical report summary, SEC filing), Port Hedland
  (Mining Technology, Argus) and Esperance (Argus) for Australia, as options in the order of the
  Argus loadings of September 2025, and Vitoria for Brazil (Diario do Comercio). Zimbabwe's
  concentrate takes the general transit row of Zimbabwe (Beira): no page read documents its
  corridor. A flow of the lithium
  chemicals codes declared under 1,500 USD per tonne, the price of ore rather than of a chemical,
  is left out (cleaning rule 9) of the tables, the lanes and the country figures, and listed in a note.
- **Nickel**: ferro-nickel and nickel pig iron declared as ferro-nickel (HS 720260) have their own
  tables (gross weight, not contained nickel). The ore tables mix laterite ore (tens of USD per
  tonne) and sulphide concentrate (over 2,000 USD per tonne), so a low unit value is normal for
  laterite and no ore flow is flagged for it.
- **Urea production** is FAOSTAT's (Fertilizers by Product), in tonnes of product, the basis of
  the trade tables. FAOSTAT gives no world total and its reporting countries change from year to
  year, so the table lists reporting countries only and uses the latest of the five most recent
  years whose reported total is at least 80% of the best of the five (2023 in this release: the
  2024 table has no China), and it names the large exporters it lacks. USGS ammonia production in tonnes of nitrogen is shown as a
  second basis; urea holds 46.6% nitrogen.
- **Fertilisers and sulphur** (sixth release). The nitrogen, phosphate and potash pages hold several customs
  groups each, and two pages are new (NPK, sulphur). Every HS 1992 code is in one group and every group on one page
  (`pipeline/trade/hs_map.py`); the groups, with the wording of the official list of CEPII BACI
  (`product_codes_HS92_V202601.csv`), are: urea (310210); ammonia, anhydrous (281410: ammonia in solution, 281420, is not
  loaded); ammonium nitrate whether or not in solution (310230); ammonium nitrate mixed with calcium carbonate or other inorganic
  substances without a fertilising element, calcium ammonium nitrate and the like (310240); UAN, the urea and ammonium nitrate mixtures in aqueous
  or ammoniacal solution (310280); ammonium sulphate (310221); phosphate rock (2510); DAP (310530); MAP and its mixtures
  with DAP (310540); superphosphates (310310: one code for single and triple superphosphate, so TSP has no code of its
  own); phosphoric acid and polyphosphoric acids (280920); potassium chloride (310420); potassium sulphate, SOP
  (310430); the compound fertilisers with the three nutrients (310520, NPK) and those with two of them as the second
  group of the NPK page (310551 nitrates and phosphates, 310559 nitrogen and phosphorus other than those, 310560 phosphorus and potassium); and sulphur (250310 crude or unrefined, 280200
  sublimed, precipitated and colloidal; 250390 is in the group and holds no flow). Left out: the calcium nitrate
  mixtures (310260), the other nitrogen and phosphatic fertilisers (310229,
  310250, 310270, 310290, 310320, 310390), the crude potassium salts and the other potassic fertilisers (310410, 310490),
  the tablets and small packages and the rest of heading 3105 (310510, 310590).
  The customs tonnage is the gross weight of the product as declared, not tonnes of nutrient; the tables of the
  extra groups are in none of the totals of another (the groups do not overlap, in a total, on a country page or in a
  chokepoint estimate; for Morocco's cargoes of 2024 see section 1), and the main trade table of each of the three pages keeps its own product (phosphate rock,
  urea, potassium chloride) and is named so. The shared cleaning rules (`clean.py`) treat ammonia, ammonium nitrate, UAN,
  ammonium sulphate, MAP, superphosphates and potassium sulphate as homogeneous groups, like urea, DAP and potash (rule 4 re-estimates a flow
  of 50 million USD or more whose unit value is off by a factor of three); NPK and the two-nutrient compounds (mixes of grades), ammonium nitrate with
  limestone (its pairs keep their own unit values: twelve flows between Belgium, the Netherlands and France declare 700 to 1,900 USD/t in 2006 to 2010
  against a group median of 180 to 370, and rule 4 would have trebled their tonnage), phosphoric acid
  (declared by the tonne of acid or of P2O5) and sulphur (crude and sublimed sulphur at very different prices) only get
  the gross-error rule. The sulphur page has the USGS table "Production, all forms", in tonnes of sulphur content
  (elemental sulphur and the sulphur in sulphuric acid): it is not the tonnage of the traded product. NPK has no production
  table: no free file loaded by the atlas gives it (FAOSTAT's fertiliser tables by nutrient are not loaded yet). The
  World Bank Pink Sheet has prices for phosphate rock, DAP, TSP, urea and potassium chloride only; the pages say that
  there is no free series for the other products, NPK included (the sulphur page has the USGS annual unit value of elemental sulphur and the urea page
  the USGS annual price of ammonia, section 7). A product that matters to a second page has
  one line on that page that names the first and links to it (`see` in the page file).
  Ports of the liquids and of sulphur: only a gateway row that names the group counts as "page names the cargo", so a
  fertiliser berth is not an ammonia terminal (`OWN_FAMILY` in `ports.py`). Pages read in December 2026 name the ports of the largest of these
  trades: Point Lisas for the ammonia of Trinidad and Tobago; Jorf Lasfar for the ammonia that Morocco buys, Jorf Lasfar and Safi for its sulphur
  and its phosphoric acid; Jubail for the sulphur of Saudi Arabia and Ras Al-Khair for its ammonia; Ruwais for the sulphur, the ammonia and the urea of the United Arab Emirates; Ras Laffan and Mesaieed for the sulphur of Qatar; Ust-Luga and Port Kavkaz for that of
  Russia, and Saint Petersburg and Novorossiysk for its nitrogen solutions. Where no row names the group, ammonia, UAN, phosphoric acid and sulphur keep the point used before for the fertilisers of the same
  country ahead of its general port (`LEGACY_OWN_FAMILY`, for the loading end only), so that a Gulf cargo is not drawn from the Red Sea, and that end is published as
  "port not known"; the discharge port is the general port of the country (Mexican phosphoric acid for Canada lands at Montreal and not at Vancouver through Panama). For France, one page names ammonia
  (Montoir-de-Bretagne, "a berth reserved for liquid bulk lets acids, ammonia, molasses, diester and carbon dioxide transit"); no page read names UAN,
  phosphoric acid, sulphur, vegetable oils or dry fertiliser at a French port, so the general ports answer, Fos and Le Havre, by the coast rule. The groups have lanes under their page (`COMMODITY` in `build_lanes.py`); SOP, whose trade is spread over
  174 small seaborne pairs, has a lower floor (0.01 Mt, `FLOOR` of `build_lanes.py`): its lanes cover 68% of its seaborne tonnes (the `coverage` of its lane file;
  the default floor of 0.05 Mt would keep 20%). Generated corridors: the new groups have a cap of their own, 20
  routes (`LATER_GROUPS` in `generated_routes.py`), so that the routes of the earlier groups do not depend on them (since the sixth release the ports of
  France have changed nine of the routes of the fifth release and ended two: see the generated corridors, section 3).
- **Grains, oilseeds and pulses** (sixth release). Four pages are new (barley, sorghum, sunflower, pulses) and the
  wheat, corn and rapeseed pages hold more products. Every HS 1992 code is in one group and every group on one page
  (`pipeline/trade/hs_map.py`); the groups, with the wording of the official list of CEPII BACI, are: barley (100300; malting
  and feed barley are not told apart); grain sorghum (100700); sunflower seeds (120600; oil seed, seed for sowing and snack seed
  are not told apart); sunflower-seed or safflower oil, crude and other (151211, 151219: one code holds two oils, so the group is
  "Sunflower and safflower oil"); rape, colza or mustard oil, crude and other (151410, 151490: "Rapeseed, canola and mustard
  oil"); the oil-cake and other solid residues of sunflower seed oil extraction (230630) and of rape or colza seed oil extraction
  (230640), here "meal"; wheat or meslin flour (110100); brewing or distilling dregs and waste (230330: the code of distillers' dried
  grains, which it holds with brewers' grains and other dregs, so the tables are not a DDGS series); and the dried leguminous
  vegetables, shelled (071310 peas, 071320 chickpeas, 071331 to 071339 beans, 071340 lentils, 071350 broad and horse beans,
  071390 other). Left out: malt (1107), oats (1004), rye (1002), the other flours, groats and starches (1102 to 1109), the other
  oilseeds, oils and meals (1207, 1512 other than sunflower, 2306 other than sunflower and rape), fresh pulses. The customs tonnage
  is the gross weight as declared; the tables of a product are in none of the totals of another. Pulses are one customs group for
  the main tables and the lanes; the kinds are read from the six-digit rows of the same pair and year
  (`pipeline/cache/baci_hs6_detail.csv.gz`, from 2019; the main tables' tonnage is split by the shares of the raw rows, so the
  cleaning rules are kept), as the two codes of unwrought aluminium are (`SPLITS` in `metals.py`). Barley, sorghum and sunflower
  seed have the USDA PSD tables and balance of a grain page; the sunflower and rapeseed pages add the PSD production and domestic use of the oil and the
  meal (the Oil and Meal commodities of the PSD file), and USDA's oil is sunflower oil only or rapeseed oil only, while the customs
  codes hold safflower and mustard oil too. The pulses page has no production table: the PSD file has no pulses and no other file
  on disk gives them. Wheat flour and the dregs are trade tables only and have no lanes: customs gross weight does not tell bulk from bagged,
  boxed or containerised cargo, and no free source gives the split. The shared cleaning rules treat barley, sorghum, sunflower oil, rapeseed oil and the two meals as homogeneous groups
  (rule 4), and sunflower seed, pulses, wheat flour and the dregs get only the gross-error rule. The World Bank Pink Sheet gives
  the price of sunflower oil and of rapeseed oil (the pages say that the price is the oil's), and barley and sorghum monthly to August 2020, then as the annual average of the annual workbook (section 7);
  there is no free series for the seed, the meals, the flour, the dregs or the pulses. Ports: the rows and the fall-backs
  of section 3 give each lane's ports with their basis. The sunflower and rapeseed oils take the rows written for palm and soybean
  oil (a "vegoil" gateway row), so that a palm-oil terminal can be the port of an import of sunflower oil; these two
  oils show such a port with the basis "general port of the country", unless the page names the oil itself (`GENERAL_BASIS` in `ports.py`).
  France has Rouen and La Pallice for grain, oilseeds and meal (French Wikipedia: Rouen "the first European port for cereals", 12.7 Mt in 2023, with China,
  Morocco and Algeria as its main trading partners and eight "less common destinations"; La Rochelle "second French port for cereal exports") and Montoir for soya meal, chosen against Fos by the
  partner (coast rules `fra-grain-ports` and `fra-coast-grain`): barley from France to the Netherlands is 321 nm from Rouen (65 nm of the Seine included; snapped to the coast near Dieppe, Rouen would read 196 nm), not 2,092 nm from Fos.
  The two pages give figures for the ports and none for the split between them: Rouen "12.7 Mt in 2023 (50% of French exports)" of cereals for the whole port, La Pallice 3.0 to 3.5 Mt a year of
  cereals in 2023 to 2025. The principal port is chosen by rule, an Atlas assumption with its reason in the rule: Rouen for the eleven partners
  that the Rouen page names (China, Morocco and Algeria, then, as destinations "less common" in 2023, Mauritania, Mexico, Thailand, India, Colombia, Madagascar, the United States and
  South Africa: the principle of the engine is that the page names the partner at a port, so that port) and for those of the Channel, the North Sea and the Baltic (the United Kingdom, Ireland, Belgium, the Netherlands,
  Germany, the Nordic and Baltic countries, Poland), La Pallice for every other partner outside the Mediterranean and the Black Sea (the Atlantic coast of Europe, the rest of Africa
  outside the Mediterranean, the Americas other than Mexico, Colombia and the United States, the Middle East, the rest of Asia and Oceania); and Fos stays the port
  of the Mediterranean and Black Sea partners, Russia included (its grain port, Novorossiysk, is on the Black Sea). No page says that a partner is served by
  one of the two ports only, so the other port is an option of every one of these partners: the lane page prints both distances and says that no source gives the
  split (27 of the 27 lanes of French grain, oilseeds and meal that load at Rouen or La Pallice, 20 and 7, carry the other port as an option;
  the two ports are on the same seaboard, so that no passage and no estimate depends on the choice). The page's tonnages for China, Morocco and Algeria (2.48, 2.07 and 1.15 Mt) are those of the whole port's trade with each country, not of grain,
  and the atlas does not use them: the eight "less common destinations" have no tonnage on the page, and what is assumed is the principal port of their pairs, not a quantity. Adding the eight to the named set moved the principal port of 11 of the 202 pairs with France as exporter in these twelve groups
  (barley to Colombia, India, Mexico and South Africa; pulses and rapeseed to the United States; wheat to Madagascar, Mexico, Mauritania, Thailand and the United States) from La Pallice to Rouen, 0.93 Mt in all
  (the distances are 52 to 282 nm longer; no passage, no class and no estimate changed, and no pair without France as its exporter moved). The split between the two
  ports is the atlas's rule, not a measured share. In 2024 the atlas loads 9.9 Mt of French wheat, barley, corn, sorghum and rice by sea at Rouen, 2.5 Mt at La Pallice and 1.7 Mt
  at Fos (Rouen's page gives 12.7 Mt of cereals for the whole port, and the page of La Pallice 3.0 to 3.5 Mt a year,
  so that the atlas's principal-port tonnage of La Pallice is now below the range of its page: the other port of every pair stays an option, and the page gives no split); the lanes of La Pallice carry
  no river leg (the leg of the Seine is for Rouen). Generated corridors: the eight groups of lanes share a cap of
  10 routes (`LATER_GROUPS`).
- **Metal bulks** (sixth release). Six pages are new (ferrous scrap, pig iron and DRI, chromium, ferro-alloys,
  molybdenum, graphite) and the metallurgical coal page holds the customs tables and lanes of coke. Every HS 1992 code is in
  one group and every group on one page (`pipeline/trade/hs_map.py`); the groups, with the wording of the official list of
  CEPII BACI, are: ferrous waste and scrap, the whole of heading 7204 (cast iron 720410, stainless steel 720421, other alloy
  steel 720429, tinned iron or steel 720430, turnings, shavings and the like 720441, other scrap 720449, which holds most of
  the heading, and remelting scrap ingots 720450; the grades are not told apart); pig iron, alloy pig iron and spiegeleisen
  (7201); direct-reduced iron (7203: 720310 in lumps, pellets or similar forms, and 720390, spongy ferrous products and iron of
  99.94% purity or more, which is not only direct-reduced iron); chromium ores and concentrates (261000); coke and semi-coke of
  coal, lignite or peat (270400); molybdenum ores and concentrates, roasted and not (261310, 261390); natural graphite in powder or
  flakes and in other forms (250410, 250490); and the ferro-alloys of heading 7202 other than ferro-nickel, in five groups:
  ferro-chromium (720241, 720249), ferro-manganese (720211, 720219), ferro-silico-manganese (720230), ferro-silicon (720221,
  720229) and the other ferro-alloys together (ferro-silico-chromium 720250, ferro-molybdenum 720270, ferro-tungsten 720280,
  ferro-titanium 720291, ferro-vanadium 720292, ferro-niobium 720293 and the ferro-alloys not elsewhere specified 720299).
  Ferro-nickel (720260, which holds nickel pig iron) stays in its group of the nickel page. Heading 7202 as a whole is 26.3 Mt
  of exports in the 2024 customs file, 10.1 Mt of it ferro-nickel: the page holds the other 16.2 Mt (15.8 Mt in its tables, the
  flows under 1,000 t and USD 1 million being left out). The steel group is still chapter 72 without headings 7201 to 7205 (the
  granules and powders of 7205 are in no group): its totals are the same to the tonne (the test `test_metal_bulks.py`). The
  customs tonnage is the gross weight as declared; the tables of a product are in none of the totals of another, and each page
  names the product that lives on another one by a "See" line (chromium, manganese and nickel point to the ferro-alloys page, and
  it points back to them). The ferro-alloys page opens on ferro-chromium, its largest alloy, and the four other tables follow;
  its key figure is that alloy's. Production: USGS (Mineral Commodity Summaries) gives chromite mine production in gross weight
  and reserves in Cr2O3 content (the file also gives reserves in ore, for 2024, an earlier year than the rest of the table: not
  shown), pig iron production by country (Iron And Steel, world production), and molybdenum (contained molybdenum) and natural
  graphite mine production and reserves; it gives ferrous scrap for the United States only (the United States block of the
  scrap page), a world table of ferrosilicon production only (the ferro-alloys page; none for the other ferro-alloys), and none for direct-reduced iron (that page says "No production table for it"). The
  figures of the steel industry's associations are not loaded (their terms are not settled). The World Bank Pink Sheet has no
  series for any of these products (its steel series is an index of steel products). The USGS annual prices of chromite, ferro-chromium,
  heavy melting scrap, molybdenum and natural graphite are on their pages (section 7), each with a note saying which product of the page it is the price of; the
  pig iron and direct-reduced iron page and coke have no free price series and say so, and the ferro-alloys page has ferro-chromium and 75%
  ferrosilicon, and no series for the other alloys. Ports: the rows and the fall-backs of section 3, with their basis. Chromium ore takes the ore rows, coke only a row that names it, and where no page
  names the cargo, scrap, pig iron, direct-reduced iron and the ferro-alloys take the general port of the country, as steel does. The atlas gives Turkey, for scrap, pig iron and
  direct-reduced iron, the ports of its two steel works named by the Erdemir page (Karadeniz Eregli on the Black Sea, Iskenderun on the Mediterranean; the page names
  the works and the port of Eregli, not the cargo, and the basis printed is "page names the plant, not the cargo"), chosen by the partner (coast rule `tur-coast`: the Black
  Sea partners take Eregli, the others Iskenderun, with the general port of Izmir as the second option), because Mersin, the only other general port, is on the far coast from the Black Sea partners. Turkish chromite loads at Gemlik or Aliaga (Türk Maadin, page read in
  December 2026: each mine has its own export port, no split), and the ferro-alloys at the general port. The Erdemir page names the steel works and not where scrap lands, so the share that the Turkey page prints for a
  port (Iskenderun 89.9% of the scrap imports) is the share of the atlas's tonnes that its typical port carries, an allocation by rule, and the freight block says so before its figures
  (`freight.note` of the profile). Scrap, pig iron and
  direct-reduced iron sail in bulk carriers all the same, and the chokepoint estimates compare them with the dry-bulk ships of PortWatch. Molybdenum and graphite are tables only, without lanes. The shared cleaning rules apply only the
  gross-error rule to these groups (rule 3 of section 1): none is a single graded product, except coke (HS 2704), one product priced by the tonne. Mozambique →
  India 2016, 65 Mt declared for USD 245 million (4 USD/t), would triple the world and seaborne series of that year (91.8 and 82.4 Mt against 31.6 and 22.4 Mt in
  2015). Rule 4 can repair such a row as a flagged Atlas estimate (1.3 Mt), so coke was tried in it; rule 4 is checked on the
  fourteen groups of the three batches that it covers, with one criterion: where the pairs that rule 4 would re-estimate declare, in at least three other years,
  a unit value beyond the factor 3 on the same side, and carry more than a tenth of the tonnes that rule 4 adds or removes over all years, the group leaves the
  set. Rule 4 re-estimates 15 rows in 7 of the 14 groups (potassium sulphate 1, UAN 1, ammonium sulphate 1, sorghum 2, sunflower oil 1, rapeseed meal 2, coke 7) and
  none in the 7 others (the largest change of a world total of a year is 8.0%, sorghum 2019); no re-estimated row of the 5 groups that stay belongs to such a pair.
  For coke 3 of the 7 rows do (33% of the tonnes: China → United States 2002, 2003 and 2005), and for sunflower oil the one row (Ukraine → Nepal 2021), so both
  groups leave the set and keep the reported tonnage of their rows (coke: Belgium → France 2004, China → Brazil 2009, China → India 2006 and 2007, China → United States 2002, 2003
  and 2005; sunflower oil Ukraine → Nepal 2021). China → Brazil 2009, 108 kt declared at 825 USD/t, is one of them: the pair's own unit value is 467 to 518 USD/t in 2008 and
  2010 to 2012, the years of the Chinese export tax, so the criterion keeps the reported tonnage rather than the 340 kt that rule 4 would estimate.
  Since the sixth release (a choice made without the owner, listed in PROGRESS.md) the atlas drops all of Mozambique's coke by rule 5 of section 1 (`DROP`): the EIA series of coke production gives
  Mozambique none in any year, and its exports under the code (16 years, 2005 to 2024: 65.2 Mt in 2016, 65.0 Mt of it to India at 4 USD/t, 3.8 and 8.7 Mt at 26 and 56 USD/t to India in 2021
  and 2022, 1.63 Mt in 2024) are probably coal declared under the coke code, a hypothesis that no source establishes. The world coke series reads
  26.6 Mt in 2016 (was 28.1), 28.3 in 2017 (39.8), 32.2 in 2021 (38.6), 31.5 in 2022 (41.5) and
  32.9 in 2024 (34.5), and India's coke imports of 2024 5.4 Mt (6.5). The coke page says what was left out (1.63 Mt in the customs file of 2024) and that these rows
  are not counted, and its note on the tables that hold under 97% of the file agrees with it. After the rule the customs series of the page is above the EIA export table of the same page
  in 17 of the 20 years 2005 to 2024 (below it in 2006, 2007 and 2016), and more than 10% above it in 2008, 2009, 2010, 2011, 2012, 2019, 2022 and 2023: the two sources count different things
  (HS 2704 is every coke and semi-coke of coal, lignite or peat; EIA's table is metallurgical coke by country) and the atlas does not reconcile them. Coke, pig iron and direct-reduced iron are in the unit-value check K13. Generated corridors: the nine
  groups with lanes share a cap of 10 routes (`LATER_GROUPS`).
- **"Other countries"**: where USGS lists producers in full, its own "Other countries" line is shown
  as the last row, apart from the countries it names; countries it names beyond the first rows drawn
  are counted in a separate line, not in "Other countries". **Shares on the sum of the lines**
  (one rule, in `ranked()` and `Usgs.ranked` of `build_commodities.py`): where the country lines
  (with USGS's "Other countries" line, drawn or not) differ from USGS's rounded world total by more
  than 0.05% (`LINES_OVER_WORLD`), above it or below it, the shares are computed on the sum of the
  lines. Below it only counts for a table that has an "Other countries" line, which covers every
  producer the table does not name, so that the lines are the whole (zinc: 12,540 kt against a
  published 13,000; gold production: 3,250 against 3,300 t); above it counts for every table
  (17 tables in the 2026 release, from manganese reserves, 1,798,000 against a published
  1,700,000 kt Mn, to silver reserves, 610,400 against 610,000 t). A table without that line whose
  lines fall short of the published total (nickel reserves, lithium production) keeps the published
  total, and its "Rest of world" is what the source does not list. The table keeps the published
  total as `worldPublished` and says so in its note, and the key figure of the page stays the
  published total.
- **Rice** flows are converted from paddy (HS 100610) to milled equivalent at the USDA PSD milling
  rate of the exporter (the world average where PSD has none), the factor and its market year being
  written in each row's note. Such a row is an Atlas conversion, not an estimate: its note starts
  "Atlas conversion", it carries no estimate mark, and its tonnage keeps three significant digits.
- **Metals pages** (`pipeline/commodities/metals.py`; tests in `pipeline/tests/test_metals.py`):
  - **Shares on the sum of the lines**: the rule of the "Other countries" paragraph above, which
    holds for every USGS table of these pages.
  - **Two USGS years.** The USGS file holds two columns, 2024 and 2025. Both are shown side by side
    on the page, from the series by year, in the words the file supports: values it marks
    "Estimated." are USGS's own estimates, shown with an "e". The file does not call either year
    "revised".
  - **Apparent consumption** of refined copper, primary aluminium and crude steel is an Atlas
    estimate: production plus imports minus exports, by country, for 2024, the year of both the
    USGS column and the customs data. Production is USGS refinery output (copper), smelter output
    (aluminium) or raw steel; trade is refined copper HS 7403 only (HS 7402, unrefined copper and
    anodes, is left out: the six-digit split comes from `pipeline/cache/baci_hs6_detail.csv.gz`,
    written by `pipeline/trade/extract_hs6_detail.py`), unwrought aluminium HS 7601, and steel
    products HS 72 without 7201 to 7205 in product weight, not converted to crude-steel equivalent
    (no conversion is read on a page). Imports and exports are summed from the cleaned customs frame
    before any rounding (a flow of 22 t is not lost to a table in Mt). A country is listed when USGS
    gives its production and the customs extract has its imports and its exports; one with no import
    or no export row (the extract omits flows below 1,000 t and 1 million USD) or with a negative
    result is left out, and the note says which row is missing: it is not counted as zero, and it is
    not a gap in USGS production. A country that trades but has no USGS production line is not in the
    table, which is therefore not a ranking of the world's consumers: no rank is printed (`norank`),
    the remainder is "Countries not listed", and the note names the largest of those countries by
    customs net imports (imports minus exports, arithmetic on the customs figures): their apparent
    consumption is that plus their own production, which is not known and is not counted as zero. Stock
    changes are not known. The world total is USGS's world production of the same year (trade nets
    out in the world): the total USGS publishes, or the sum of its lines where that sum and the total differ by more than 0.05% (a lower sum only where there is an 'Other countries' line) or where USGS gives no total; each table says which, and the shares and "Countries not listed" are computed on it. Rows carry the
    source id `atlas`, three significant digits in the file and two on the page, and their three
    inputs in the note. The United States apparent consumption that USGS states (a different
    definition for each product, given beside it) and its net import reliance (Fig2 of the Mineral
    Commodity Summaries, with the main sources of its period) are shown as published figures, their year
    and period read from the names of the file's columns, apart
    from the estimate. worldsteel's tables are not copied.
  - **Value and unit value.** Rows of the customs tables and the flows of the metals pages carry the
    declared value (`usd`, USD) and the unit value (`uv`, USD per tonne, three significant digits at
    most). The unit value is the quotient of the unrounded value and tonnage, in the tables as in the
    flows, so that the two agree; customs give whole tonnes and whole thousands of USD, so a row of
    22 t or of 5 thousand USD carries fewer digits and shows fewer.
    A row with 10% or more of its tonnage estimated from the declared value, and every flow whose
    tonnage is an Atlas estimate, has no unit value: the value was used to estimate the tonnage.
    The fine-metal tables of gold, silver and platinum-group metals show the value only.
  - **Concentration.** For every table with a world total: the share of the first country, of the
    first three, and the Herfindahl index (the sum of the squares of the countries' shares in
    percent, from near 0 to 10,000), computed on the countries the table lists. Where USGS's "Other
    countries" line is large the countries cover less than the whole: the index of the whole market is
    at least the figure shown. Only tables of the world are counted: the tables of the 27 member
    states of the EU (`scope` "EU"), whose shares are of the EU total, have none.
    It is arithmetic on published figures and carries the estimate mark only where a row is an
    estimate.
  - **Notes on trading places.** A country that both imports and exports the same product in
    similar tonnages (each at least 1.5% of its table, the smaller at least half of the larger) and
    that the page's USGS tables do not name as a producer gets a note on both rows, worded as a
    possible reading and fitted to what the table counts (ore or concentrate "bought, blended or
    shipped on", metal "bought, stored or shipped on"). A smelting or refining country that USGS
    does not name (Thailand for tin) carries the note too.
    A flow declared at under half of the tonne-weighted median unit value of its product (unwrought
    aluminium, refined copper, zinc, lead, tin, alumina, coke, pig iron and direct-reduced iron) is flagged by check K13
    (`pipeline/trade/checks.py`) and worded as a hypothesis through the caveat registry
    (`caveats.py`), with the metal's Pink Sheet price beside it where the repository has one.
    Unwrought aluminium is shown by code, HS 760110 (not alloyed) and HS 760120 (alloys).
  - **Iron content** of iron ore (production and reserves) is the USGS table as published.
  - **Apparent consumption of alumina** (the bauxite page) is built as that of copper, aluminium and steel above, for one more product whose
    production and trade are in one unit: alumina refinery output (USGS, calcined-equivalent weight, the file's own words) plus imports minus
    exports of alumina (HS 281820, gross weight, CEPII BACI), by country, for the year of both the USGS column and the customs data. Its world total is taken by the same rule. Its unit
    is "Mt alumina", so that the map's legend and the tooltips do not read as bauxite, and it is an Atlas estimate (`atlas`) that is not a
    ranking. Trade in HS 281820 includes alumina sold for chemicals and other non-metallurgical uses and production is refinery output, so
    the result is alumina taken up by smelters and chemical plants, not metal and not the use of aluminium. A country with a refinery line
    and no customs row on one side is left out and named in the note with the same words as for copper (Russia and the United Arab Emirates are
    among them in the file read); a country whose result is negative is left out and named. The map's measure "Consumption" is enabled for the
    page and colours the countries of the table. The page's key figures do not change (`summary.consumption` is not added).
    **Products tried and not built**: iron ore, chromite, natural graphite and bauxite itself, because for a large exporter the result is a
    small difference of two large numbers measured on different bases (marketed or usable ore against declared tonnage), so that an exporter's
    "consumption" is not informative and the countries left after the rule are few; and pig iron, because trade is under 1% of production
    and the result would equal production.
    **One year guard for four tables**: the tables of apparent consumption exist only when the USGS year before the edition's own year is the
    customs year (the USGS column and the customs data must be one year). When it is not, which happens when a new USGS edition comes out before
    the customs file of its year, **the four consumption tables (copper, aluminium, steel and alumina) vanish together** and the coverage
    file's floor warns. This is the known behaviour of the builder and is not changed here: the USGS file holds both columns, so using the
    column of the customs year would be a change of method.
  - **Smelter capacity** of primary aluminium (USGS "Yearend capacity", the aluminium page, a table of its own beside the smelter production
    table) is the USGS table as published: year-end capacity by country, for the year of the edition and the one before, so that it appears in the
    fold of the two USGS years. USGS marks the later year as its estimate, and the table's note says so. No ratio of output to capacity is stored in
    a file. The fold "Output against capacity" of the page (`web/src/lib/capacityUse.ts`) divides the page's production table by this table, country
    by country, in the browser, and only when the two tables are of the same year and in the same unit: it is the arithmetic of two USGS figures, not
    an estimate by the atlas, and it is "output against year-end capacity, estimates": the output is a USGS estimate and the capacity is a year-end
    figure, so a ratio can exceed 100% and is not a measure of use during the year. A country that is in one table only is not a row; the world line
    is the ratio of the two world totals, which include the lines USGS calls "Other countries", not shown in the fold (the sums of the lines of
    each table, the sums the shares rest on); a ratio is printed as a whole percent.
  - **Platinum and palladium production** (the platinum-group metals page) are two USGS tables as published, "Mine production: Platinum" and "Mine
    production: Palladium", by country: the file is in kilograms and the tables are in tonnes ("kg converted to t"), each with its line "Other
    countries" and each with the two years of the file in the fold of the two USGS years. The page's production table is their sum, country by
    country, with the fields of every other USGS table: its line "Other countries" is the sum of the two lines of that name, its world total is the
    sum of the two published rounded world totals, replaced by the sum of the lines when the lines add up to more than that, or to less by more than
    a rounding margin (the shares rest on it), and `worldPublished` is **the sum of the two published rounded world totals** (not a USGS world total of
    this table). Its series by year has the year of the edition and the year before it, the later one being the table the page shows; the year before
    the edition's own year, when its rows are absent from the file, is left out of the series with a warning and the build goes on; the edition's own
    year is the page's table, and a file without it stops the build. The tables hold no rhodium, ruthenium,
    iridium or osmium: USGS gives none of them by country.
  - **Ferrosilicon production** (the ferro-alloys page) is the USGS table as published, in thousand metric tons of silicon content, the file's own words for
    the chapter. **USGS's world total excludes the production of the United States** (the file withholds it, "W"), and the note says both,
    in USGS's words ("Excludes U.S. production") and by naming the United States among the countries not given as a number.
  - **The United States blocks of molybdenum and natural graphite**: the apparent consumption that USGS states for the United States (2024 and
    2025, with the file's own definition) and, for graphite, its net import reliance (Fig2). Molybdenum has no reliance line in that file, so its
    block holds the consumption lines only. The line "Consumption, reported" of gold is a different statistic and is not added.
  - **Countries a USGS table marks NA.** The file marks a value "W" (withheld to avoid disclosing company proprietary data) or "NA" (not
    available): different words for different facts, and the reader keeps both as the file gives them (the default reading of "NA" as a missing
    cell is off). The note of a table names the countries that have no number with the code the file gives: "(W = withheld)", "(NA = not
    available)" or, where both occur, "(W = withheld, NA = not available)". A country whose value is neither a number, W nor NA keeps its own text.
    The line "Other countries" with NA is not a country and is not named.
  - **One rule for the tables of USGS.** Every table of source `usgs-mcs` of the 23 metal and mineral pages (production, refinery, reserves and
    the further tables) follows one rule, which a test reads from the published files: **(1)** with a line "Other countries" (`other`), the world
    total is the sum of the countries and that line within the rounding of USGS's figures (0.05% of it and 0.05 of the unit); **(2)** without it, the
    world total is the sum of the countries (the published total, when it differs, is `worldPublished`), or the countries add up to no more than
    the world total plus 0.05%, the difference being what the source does not list by country; **(3)** the countries that USGS names beyond the
    rows drawn are counted in `hidden`, with their number and their sum. `worldPublished`, where present, always differs from `world`. The
    production table of the platinum-group metals page, which adds two USGS tables, follows the first branch like the others: its `worldPublished`
    is the sum of two published totals, not a USGS world total of that table.
  - **Importer in transit** (`transit_notes` in `metals.py`). The hub rule above needs the country in the export table too, so
    it never fired for Mozambique, which customs data record as the second importer of chromium ore and of ferro-chromium (South African ore and alloy,
    received overland) with no production and no material export. A row of an import table gets a note when the country has at least 10% of the
    table's world imports, no line in the page's production tables, no export line of note (under 1.5% of the world exports and under a tenth of its own
    imports) and most of its imports are overland in the pairs file of the group (`m` = land). The rule is a detector: it prints a note only for the rows of
    a reviewed table (`TRANSIT_REVIEWED`), because it cannot tell from the tables on disk a transit country from a neighbour that uses the product. It
    finds four rows in this release. Two are reviewed: Mozambique's imports of chromium ore (Chromium page) and of ferro-chromium (Ferro-alloys page).
    The note says what the customs data record, that these tonnes may be cargo in transit to a port and not the country's own use, as a reading and not as a
    finding, and why the row was kept: the ore and the alloy come overland from South Africa, the first producer in the USGS table of the Chromium page;
    Mozambique has no line in that table (each clause is checked against the built pages by `test_fncd.py`). The note computes what the country's own
    exports are from its row of the exporters table, never "not an exporter": "has no production line in the tables of this page and exports of
    41 kt (0.15% of the world exports, 0.47% of its own imports)" for the chromium ore, 21 kt (0.27%, 1.8%) for the ferro-chromium. The page repeats it in its notes (a row note is a tooltip) and the country profile line
    carries it. The other two rows (Saudi Arabia's imports of direct-reduced iron from Oman and Canada's imports of MAP from the United States) are an
    overland delivery to a neighbour that uses the product, the plain reading: they get no note and are listed in `pipeline/commodities/QA.md` as "detected,
    no note". The overland test keeps the rule off the importers that consume the product and receive it by sea (Japan's coking coal, Morocco's ammonia and
    sulphur). It reads the main table of the pages in `TRANSIT_NEW_PAGES` (sulphur, NPK, barley, sorghum, sunflower, pulses, rapeseed, ferrous scrap, pig iron, chromium, ferro-alloys, molybdenum and graphite) and the further tables of the pages that list several customs groups (`EXTRA_GROUPS`: the urea, phosphate, potash, NPK, wheat, corn, sunflower, rapeseed, pig iron, metallurgical coal and ferro-alloys pages); the main table of every other page is not read. Three pages were read for a statement that South African chromite
    is shipped through Maputo: the Port of Maputo article says that its record volumes of 2023 came largely from South African mines and that transit
    cargo is a large part of the traffic of the ports of Mozambique, and does not name chromite, so no source is cited and the wording stays a possible
    reading.
    The same kind of note is written for an importer that is the transit port of a landlocked country in the engine's transit tables (`TRANSIT` of
    `gateways/energy.py`), where the customs figure reads like that country's own trade: Djibouti, second importer of the two-nutrient compound
    fertilisers in 2024 (1.64 Mt, probably counted twice, 0.82 Mt counted once: section 1; 0.04 Mt in 2015), is the port that the transit table gives Ethiopia ("Principal maritime outlet for Ethiopia's trade", Wikipedia, Port
    of Djibouti), and no import of the product by Ethiopia is recorded in 2024 (0.96 Mt in 2023); the row and the page say that some of these tonnes may be Ethiopian cargo declared
    at the port, a possible reading, not established here.
- **USDA crops: forecast, estimate, balances, EU member states, Russian grain** (audit M-076, M-025, M-024, C-104, C-045).
  - *Year rule*, in `_latest_inputs()` of `build_commodities.py` and nowhere else: the page shows the newest marketing year the PSD
    file holds (`PSD_MY`, 2026/27 in the November 2026 file), which USDA publishes as its forecast of the year in progress, and
    beside it the year before (2025/26), USDA's estimate. The file has no column for either word: they are given by position
    (the newest year, the one before it), the atlas's own words, and the production table and the Balance block say so in one
    sentence (`YK_RULE`; USDA's World Agricultural Production circular heads the same two years "Prel." and "Proj." in its
    tables and writes "estimates" and "forecasts" in its text). With a History year the USDA tables follow that year (the slider stops
    at 2024, so 2024/25 at most) and the page says that the estimate and the forecast are shown when History is closed. The table, the key figure, the history file and the map colours all follow the
    same year. The month of the report is the file's own `Calendar_Year` and `Month` of the newest revision of the commodity's rows
    for that year (coffee is revised twice a year, the grains monthly); it is printed on each table ("USDA report of November 2026").
    PSD adds the next year in May, and the rule moves on with it. Comparisons with customs data (the checks K1 and K2, the
    discrepancy lines, the rice milling rates) keep the marketing years of the customs year (`PSD_EST`, the estimate year).
  - *Balance of a crop* (`Psd.balance`, `data/commodities/<id>.json` key `balance`, page block "Balance"): harvested area, yield, production,
    beginning stocks, domestic use with its parts the file gives (crush, feed, food, industrial; for sugar, human consumption and other
    disappearance), exports and ending stocks for the estimate year and the forecast year side by side, and the same stocks for China
    and for the world without China. The world is the sum of the countries the file lists (it has no world row). Stocks-to-use is
    ending stocks divided by domestic use of the same market year (total disappearance for sugar), exports not counted; USDA's own
    `Stocks-to-Use` attribute of a cotton country divides by domestic use plus exports, so the two differ a little. Yield (production
    over harvested area), the world without China and the ratios are arithmetic on two USDA figures of the same year: source `atlas`, a
    note that says how, no "Atlas estimate" mark, printed in italics. The Thai sugar stock, which the file puts above the year's
    production, carries a note with the two figures of each year, not an explanation.
  - *EU member states*: USDA PSD counts the European Union as one entity, trade between members left out, and its row stays
    as it is. The member states have their own tables beside it, each with its own source and year, which are not added to the USDA row
    and need not agree with it: production from FAOSTAT crop production (`pipeline/cache/faostat_eu_crops.csv`, calendar year, wheat, maize,
    rice as paddy, soya beans, rapeseed, sugar beet as crop weight; shares are of the EU total, the FAOSTAT world total is kept as `worldAll`), and
    customs exports and imports from the cleaned CEPII BACI frame, trade between members included, each member's total split into the part
    with other members and the part with countries outside the EU. For the European Union as a whole, the same split is written on the
    USDA row (`eu` of the exports and imports tables): intra and extra add up to the members' total, and the extra part is the figure
    comparable with USDA's. The tables of the member states carry `scope: "EU"`, `scopeLabel` ("EU member states"), `world` (the total of
    the 27, the base of their shares) and `worldAll` (the world total of the same source and year). On the map, exports and imports
    keep USDA's European Union value on every member state (one source, one year, one definition of trade: customs figures that
    include trade between members would stand beside USDA's on one scale; those tables are `noMap`, rice included), and the tooltip
    of a member says that USDA gives the European Union as one entity and names the table that holds the member's own trade.
    Production is coloured with the member's own FAOSTAT figure, as its share of the FAOSTAT world total, when the table is on the
    basis of the USDA table (the latest year only, it has no series by year); the legend names both sources and years. Rice (paddy)
    and sugar (beet) production stay on the USDA value.
  - *Russian grain*: Russia has not published its customs data since 2022, so its flows rest on what importers declare. The caveat
    registry (`pipeline/trade/caveats.py`, `_grain_gap`) states, for wheat, maize, soya beans, rapeseed, soybean meal and oil, the
    customs figure against the two USDA marketing years that overlap the customs year, the percentage by which it is below
    them, how much of the customs tonnage is the atlas's own estimate from the declared value (cleaning rules; wheat 2024: 11.6 Mt of
    34.5 Mt, mostly Egypt) and the gap on the tonnage as reported alone, and the importers that took the grain in the three years 2019 to 2021 (0.5 Mt a year or more) and have none recorded in the
    build year, whose flows and lanes therefore show 0. The page shows it once, above the flows (`gaps` of the commodity file). The
    atlas does not scale the flows or lanes to the USDA total.
- **Publishers cited for a few figures only**: GIIGNL (world LNG trade and the ten largest exporters, see "LNG" above) and IGU (world LNG trade), the World Steel
  Association (world crude steel production, 1,848.9 Mt in 2025, World Steel in Figures 2026, data finalised 8 June 2026, which revised the 1,849.4 Mt of its press release of 23 January 2026; its terms of use do not allow its country table to be reproduced without written consent, a clause that the registry records, so the steel page keeps the USGS table), the World Gold Council (world mine
  production) and the International Cocoa Organization (world cocoa bean production and world grindings per crop
  year). Each figure carries its publisher, year and link and stands beside the atlas's table; their
  tables are not copied.
- **World totals cited from the study groups**: the copper page shows three figures of the International Copper Study
  Group's monthly press release (world refined production, refined usage and the balance of the two, for the period each
  names), and the lead and zinc pages show the International Lead and Zinc Study Group's forecast of refined and mine
  supply for the year, each with its period, its release date and a link to the group, in a folded block that
  stands below the country tables, the lanes and the latest months and above the two years of USGS figures.
  Each row carries a word: *preliminary* for the ICSG figures (the release says its data "should be
  considered preliminary, as some figures are currently based on estimates and could change") and *forecast* for the
  ILZSG figures (they are the Group's forecasts of its sessions, not reported production). The atlas prints no row as
  "reported". A forecast is never in a table of production, in a key figure, in a share or in a sum; the atlas does not
  convert, round or combine these figures, and prints each as the release prints it. The one computed row, refined lead
  supply over lead mine supply, is arithmetic of two published figures of the same forecast, to two significant digits,
  and not an estimate. A row disappears when its release is older than its `maxAgeDays` (copper 75 days, lead and zinc
  200 days; the numbers are in `data/reference/metals.json`, which `pipeline/commodities/build_reference.py` writes), so a
  figure never stands for a year after the group has moved on. Each figure is typed in one place,
  `pipeline/commodities/cited_totals.json`, as the sentence or table row copied from the release (`quote`) and the number as
  it is printed (`find`, which stands once in the quote); the value is parsed from that number, and the registry texts of
  both groups take their date and count from the same file. The permission is the groups' own: "Reasonable extracts are
  permitted for the purpose of comment or review provided the International Copper Study Group is acknowledged as the
  source" (https://icsg.org/copyright/, read 1 December 2026) and the same sentence with the International Lead and Zinc
  Study Group (https://www.ilzsg.org/copyright/, read 2 December 2026); their disclaimer pages (copies saved by hand on
  8 December 2026) disclaim warranty and liability and have no sentence on reuse. No file of these figures is offered, no
  table is copied, and the Bulletins, which the groups sell, are not used.
- **Full lists and "Rest of world"**: every table stores every country the source gives a value for
  (a value that rounds to 0 in the table's unit is left to the world total). The page draws the
  first ten rows (five in the tables of exporters and importers that open with it), then "Rest of
  world": the world total minus the rows drawn and the source's own
  "Other countries" line, with the number of countries it holds and, when the world total holds
  amounts the source does not give by country (codes that are not countries of the atlas, regions,
  rounding), the words "and amounts not given by country". "Show all (N)" opens the full list.
  Aggregates are never counted as countries; the one aggregate row is USDA PSD's European Union
  (printed "European Union", plain text, no country page), and no member state is listed in the same table: the crop pages
  have tables of the member states from other sources (see "USDA crops").
- **Series by country and year** (`pipeline/commodities/history.py`, `data/commodities/history/<id>.json`):
  each year is rebuilt by the same table writer as the latest table (same reader, cleaning rules,
  world total and estimate marks), so the latest year of a series is the table of the page (the
  builder, the validator and the tests check it). Years: CEPII BACI 2005 to its latest year, EIA
  2005 to the year of each table, USDA PSD marketing years 2005/06 to the latest, USGS the two years
  of the edition, labelled only "as published in USGS MCS 2026" (USGS marks single values
  "Estimated.", shown as the source's estimates; the file gives no word such as "revised" for a
  year). With a History year, a table that has the year shows its ranking with the shares on that
  year's world total; a table without it stays the latest and says "no series for" the year. A
  past-year table keeps the caveats of its table, except a caveat written for some years only
  (`caveatYears`: the LNG comparisons with the industry totals and the uranium comparison with mine
  output are for the latest year, the LPG caveat for the years in which the United States is
  converted from barrels per day, the coal reserves caveat from 2014, the crude oil caveat on
  Iran, which has no row, for the latest year, and the warnings on Morocco's cargoes probably counted twice, for the year read,
  which have no other form), which gives way to its short or general form (`caveatShort`,
  `caveatPast`) in the other years; an Atlas-estimate table keeps its method note. Rules of the
  series, each stated in the series note on the page:
  - a group read from a customs code only from a given year (spodumene, `FIRST_YEAR` of
    `build_lanes.py`) has its series start that year, with the same sentence as the lanes;
  - a value far out of line with the years around it is kept in the file with a flag (`out`), not
    ranked and not drawn: the world total of that year is 1.3 times above or below both neighbouring
    years, one country is 3 times above or below both its neighbours (or 3 times above its one
    neighbour where its series starts or stops) and carries half or more of the world's departure,
    and, where the source gives a declared value (CEPII BACI), that value did not move with the
    tonnage (a unit value within a factor 2 of the neighbouring years means a real change, kept).
    In this release it flags Namibia's uranium exports and Canada's uranium imports of 2009 and
    China's cobalt imports of 2016 (EIA's United States LPG consumption of 2021 is no longer
    flagged: it is replaced, see "Energy pages from the EIA file" below); the past-year table
    gives the figure, says it is out of line and computes the shares on the world total without it.
    Falls and rises spread over many countries (2009, 2020, 2022), Libya's crude oil exports of 2020,
    Russia's wheat exports of 2010 and Malaysia's bauxite exports of 2015 (whose declared value moved
    with the tonnage) are not flagged;
  - USDA PSD's European Union row is the source's own entity: it is "EU-25" in sugar 2005/06 and
    holds the United Kingdom until the file gives the United Kingdom a row of its own (2016/17 for
    most commodities). The row is named for what it is each year, its trend line breaks where it
    changes, and no change is computed across the break; the atlas does not add or remove members;
  - a country that split or changed code inside the period (Sudan and South Sudan, Serbia and
    Montenegro, the Netherlands Antilles; the last year of each old code is read from the CEPII
    country list) gets one sentence in the series where the new country's figures start, and no
    change is computed across that year;
  - a country that held 5% or more of the world total and has no figure after a given year is named,
    with its share, because the world totals of the later years leave it out.
  "Largest changes" lists the five largest increases and decreases from the year before to the year
  shown (the latest year without a History year; nothing to compare with in the first year of a
  series). A country with no figure on one side counts as 0 there and shows "none in" that year
  instead of a percentage; a country under 0.1% of the world total the year before shows no
  percentage either. The lane table's "Change" column follows the same rules on the lane series: no
  change against a year without a customs record or with a hidden figure (flags `nodata`,
  `suspect`), a mark on a change with a flagged year (`est`, `check`).
- **Energy pages from the EIA file** (`raw/eia/INTL.txt`, EIA International Energy Data, public domain; the
  families of series it holds are listed by `pipeline/commodities/monthly.py`'s `scan`).
  - *Monthly blocks* (`pipeline/commodities/monthly.py`, `data/commodities/monthly/<id>.json`, loaded on demand
    by `EnergyMonthly.tsx`): the last 60 months of EIA's monthly series. Crude oil production by producer (every
    producer with 0.1 kb/d or more in the baseline year), OECD imports by origin (petroleum and other liquids,
    not crude alone; the Persian Gulf and OPEC are EIA's own groups, which overlap: Qatar is in the first and
    not in the second), petroleum stocks and, for the refined
    products page, oil demand, and for the LPG page natural gas plant liquids. Every series carries three
    figures, each with its month, and a change: the average of the year before the latest month (the twelve
    months weighted by their days, which equals EIA's own annual figure: the validator and the tests check it),
    the lowest month of the latest year, the latest month, and the latest month against the average in per cent.
    These are arithmetic on published figures, not estimates. A month that EIA gives as withheld ("w"), not
    available or absent stays empty and nothing is filled in; a series whose last month is more than a year old has
    stopped and is left out. The Gulf total adds Saudi Arabia, Iraq, Kuwait, Qatar, the United Arab Emirates, Iran
    and Bahrain month by month, only for months in which all seven have a figure. The block of the year so far
    against the year before ("Monthly production in 2026 against the 2025 average") is shown only once the year has
    three months.
  - *Months without a figure in the imports by origin*: EIA leaves a month out of an origin's series when it has no
    figure (the file has the other markers "--", "NA", "w" and "ie" too, and publishes zeros as 0: 1,716 zero months
    in these series). Neither the file nor the EIA Open Data documentation read on 23 November 2026 says that an
    absent month is a month without imports, so the atlas does not fill it: the month is shown as "no figure", the
    average of the year before is shown only when its twelve months have a figure, no lowest month is printed for an
    origin with a month missing in the year, a latest month that has no figure is not replaced by an older one
    (the last figure is named with its month), and the note under the table counts the months missing. An origin
    is left out only when the months of the year before that have a figure average under 1 kb/d; never for an
    absent month.
  - *A failure of the monthly step* (EIA renames or drops a series: `monthly.py` refuses a changed series name) does
    not stop the commodity build: nothing of the monthly files is written, they keep their previous content, the
    builder says so in its output and in QA.md and ends with exit status 3, which the annual job
    (`pipeline/annual/update_annual.py`) records as the source `build-monthly` failing (the commodity step itself
    is recorded as a success), so that the next run tries again and the usual alert after three failures applies.
  - *Stocks*: EIA gives monthly petroleum stocks (crude oil and products together, not split) with a figure for the
    OECD, OECD Europe and eight countries (the United States, Japan, Germany, South Korea, Canada, France, Italy,
    the United Kingdom); it marks the others withheld, and the atlas shows none for them. Days of cover are the
    stock of a month over the oil demand of the same month, both from the same file: arithmetic on two published
    figures, labelled as such.
  - *No monthly series*: the file has none for LNG, none for refined-product or LPG production and trade
    (the production series end in 2014); the pages say so and the atlas estimates none.
  - *Reserves and refining*: the only reserves series of the file is coal; it has no proved reserves of crude oil
    or natural gas, and no refinery capacity, throughput or runs (the series with "refinery" in the name are a
    processing gain and LPG and ethane production). The search is repeated by a test, which fails the day the
    file holds them. The reserves tables of crude oil and natural gas come from another source: see "Proved reserves of oil and gas".
  - *Production by country that EIA stopped publishing* is shown with its year and says that the series end:
    refined petroleum products and LPG production, 2014. Natural gas plant liquids (ethane, propane, butanes and
    heavier liquids recovered from gas) run to the latest year and are shown as their own table, "not LPG alone".
  - *United States LPG consumption*: EIA's tonnes have no United States value after 2021, and its world total in
    tonnes leaves the country out from 2022 (the sum of the countries equals it); the same series exist in thousand
    barrels per day for every year. The missing years are that figure converted at 11.60 barrels per tonne, the
    ratio of EIA's own United States series in both units (the same in every year from 1980 to 2019). The world
    total of such a year is EIA's own world series in barrels per day converted at the same ratio, when that agrees
    within 1% with EIA's tonnes plus the United States (it does for 2021 to 2025: 347.98 Mt in 2025 against 303.66 Mt
    in EIA's own tonnes, which leave the United States out); otherwise EIA's tonnes with the figure added, and only
    while EIA's total equals the sum of the other countries within 0.5% (a corrected file is not counted twice).
    The tonnes of 2021 (148 Mt against 43 Mt the year before, 3.4 barrels per tonne against 11.6) are replaced the
    same way. The United States row, the table, the key figure, the map legend, the CSV, the history and the
    country profile line all say "Atlas conversion"; 2020, 5% off the ratio, stands as published.
  - *Other tables from the file*: consumption of motor gasoline, distillate fuel oil, jet fuel and residual fuel
    oil by country (refined products), nuclear generating capacity (uranium), metallurgical coke production and
    trade (metallurgical coal), and in a note the world coal production by rank (the four ranks and metallurgical
    coal add up to EIA's world total).
  - *Metallurgical coal by pair of countries* (the "Main flows" block of the Metallurgical coal page). The customs group
    `coal` holds every kind of coal (HS 2701) and is not split, reduced or renamed. The block used to list that
    group for five exporters (Australia to Japan 108.97 Mt, Russia to China 95.07 Mt, Australia to China 83.82 Mt,
    Mongolia to China 82.91 Mt) and called it all coal; since November 2026 it lists metallurgical coal from the two
    exporters whose own statistics give it by destination, each row with its source, in the year of the customs data
    (2024): **Queensland** (Australia), the producers' sales to export of hard coking, semi-soft coking and PCI coal by
    destination as the file gives it (the sheet "Export by country and coal type"), summed from the four quarters of the workbook "Quarterly Coal Sales" of the Queensland
    Government (136.99 Mt to 31 countries in 2024; CC BY 4.0, credit and disclaimer in the page's note and in
    `NOTICE.md`); and the **United States**, the exports of rank "metallurgical" as declared to the Census Bureau, as
    EIA's bulk file COAL.zip publishes them in short tons, by destination country, converted at `TONNES_PER_SHORT_TON` (51.33 Mt to 34
    countries in 2024, public domain). The words by which the page and the footer of the block describe each source are those of its file's definition (`pipeline/cache/metcoal_meta.json`). A row is a destination of at least 1,000 t: 63 rows, 31 of Queensland and 32 of the United States (two of its 34 destinations are under 1,000 t). The United
    States rows carry their customs districts of loading. The rule that PCI (pulverised coal for injection) is
    metallurgical is the atlas's: the Queensland workbook has no such column, holds PCI inside semi-soft coking
    coal before 2022 and reports it apart from 2022, so only the sum of the three types is continuous across the
    change (136.4 Mt to the named destinations in 2022 against 141.9 Mt in 2021, whereas semi-soft coking alone falls from
    40.9 to 12.5 Mt); the cache keeps the coal types apart. EIA's file does not define the rank. The two exporters count differently from each other,
    from EIA International (the tables of the page: Australia 171.1 Mt and the United States 51.3 Mt in 2024) and
    from customs data, so the flows of the two are never added to one another, and the page prints no total of
    them. They are **not a part of the customs flows** of the Thermal coal page and are not subtracted from them: a
    destination of an exporter's statistics is not always the country where customs data record the coal (Queensland sells 1.66 Mt to Singapore against
    0.14 Mt of customs coal; 7 of its 31 pairs and 7 of the 32 United States pairs exceed the customs record of
    all coal), and customs coal less the exporter's metallurgical figure is not the exporter's thermal coal: for
    Australia to India customs data record 58.24 Mt of all coal, Queensland sold 35.42 Mt of metallurgical coal, and
    the difference, 22.82 Mt, is six times Australia's own figure for thermal coal to India in the Resources and
    Energy Quarterly of December 2025 (3.78 Mt in calendar 2024, table 41, principal markets by volume). The Queensland rows are 80% of EIA International's Australian figure (New
    South Wales has no destinations in the file) and the EIA rows 100% of its United States figure. Mongolia,
    Russia, Canada and Mozambique, which export metallurgical coal, have no source by destination among those the
    atlas has read, and no list of metallurgical coal holds their coal by pair. It is read in customs data, all types
    of coal together: Mongolia to China and pairs of Russia are among the twenty largest customs pairs that
    make the Main flows of the Thermal coal page (each row tagged "all coal"), and the customs lanes by sea of
    Russia, Canada and Mozambique are in the lane tables of both coal pages (Seaborne lanes, group "Coal (all
    types)"); Canada and Mozambique have no Main flows row, their pairs being smaller than the twentieth. The rows no longer open a lane page, because the lanes of the page are customs data for all coal and
    coke (a lane of the layer is a later piece of work). The cache is `pipeline/cache/metcoal_pairs.csv`,
    `metcoal_ports.csv` and `metcoal_meta.json`, written by `pipeline/trade/extract_metcoal.py` from the two files in
    `raw/` (checks that stop it: Queensland's country and port sheets equal to the tonne in 2022 to 2025; EIA's
    destinations and districts within 0.5% of its world row in every year kept, 2010 to 2025; a 2024 total more than 2%
    from the one the notes of the page were written for, which is a guard against a changed definition and not against a revision: a
    smaller difference is printed and written to the meta file), and read by `pipeline/trade/metcoal.py`, which raises for a year the cache does not hold. Both files are
    downloaded by hand and refreshed by hand (`docs/UPDATING.md`): no scheduled job reads them, and the page says the
    dates of the Queensland file ("Data through to 30 June 2026" and "Current as at October 2026") and of EIA's (1 October 2026).

### The order of the page and its notes

A commodity page (`web/src/components/views/CommodityView.tsx`) opens on the key figures, the price and the alert banners that concern it. Then come the exporters and the
importers, five rows each with the others behind "Show all", and the five largest of the seaborne lanes; a commodity with no lanes in the atlas has the first five of its main flows in their
place. Every other block is folded under its title and opens with one click: what the key figures count, a gap in the customs record (above the lanes and the flows it concerns, with the name of
the country beside the title), the latest months, production, consumption, reserves, the main flows, the blocks of the commodity's family, the assets, the companies, the events and the notes.

- **A note is printed once.** The commodity files give every figure its complete note, so that the method of the customs extract stands in the note of a key figure, of two tables and sometimes
  of the page's notes. The page reads the notes in its own order and prints each sentence in one place (`web/src/lib/commodityNotes.ts`): a sentence that several tables share is in the block
  "Notes", with the names of its tables, and so are the notes on the series by year of the exporters and importers; a shared sentence about estimates, or about the year chosen in History, is
  under the first table that has it, with the names of the others; the method of an Atlas estimate stays whole under its table, and a second table with the same method says where it is; what the
  note of a key figure says besides the tables is under "What the key figures count"; a sentence that several rows of the main flows share is under the list, with the numbers of the rows (a
  clause that speaks of the words before it, such as "it is not established here", stays with them), and a conversion that several companies share is under their rows, with their names; the
  price that turns the declared value of a precious metal into tonnes is under the table of exporters, and a flow keeps its declared value and its customs gross weight; an estimate that the
  block "Notes" explains (Chile's copper concentrate, the LPG of the United States to Mexico) keeps its figures on the row of the flow. The balance of a USDA crop is read as one more table.
  A passage page does the same with the notes of its estimates (`web/src/lib/passageCargo.ts`).
- **What counts as the same.** Sentences are compared whole, from six words up, without regard to the capital of the first word or to the full stop at the end (`web/src/lib/notesOnce.ts`). Two notes that say the same thing in different
  words are both printed, with two exceptions. The sentences of a key figure that its table says in its own words are listed (`TABLE_SAYS` in `commodityNotes.ts`) and left out where the
  table has these words; the rule on the countries that re-export (gold, the platinum-group metals) stands in the first warning that has it. A key figure with nothing else to say is
  "counted as in the table of" its kind; one of another source than its table (the GIIGNL total of the LNG page) says where the note stands.
  A source line is not a note: each table, tile and list keeps its own, with its source and its year.
- **The files are not changed.** The notes are whole in `data/` and in the title of a tile, and a CSV file keeps the notes of its rows, the method of an estimate and the warning of its table, without the clauses that quote UN Comtrade and the two Moroccan publications (section 1).
- **A place is kept while the page loads.** The first part of the page is drawn once, when the names, the figures, the prices and the alerts (and, for a year chosen in History, the series by
  year) have been read or cannot be; a block whose file arrives later keeps the place of its title, and the lanes a place of about their height.
- **A country page draws its first part once too** (`web/src/components/views/CountryView.tsx`): the key figures, the alerts, and the suppliers and customers of the commodity chosen come
  together, when the names, the profile, the alerts and the pairs have been read or cannot be. The key figures stand in the text that scrolls, as on the other pages, and only the region and the
  name of the country stay above it: on a phone, with the panel at half height, the three key figures of the United States left the text a quarter of the panel.
- **Every page opens at its top**, whatever page was open before it and wherever its text was left (`web/src/components/DetailPanel.tsx`). Two pages of one kind are drawn in the same place:
  the panel puts the text back to its start when the page changes. A link that names a company (`co=`) then opens on the row of that company.

### Proved reserves of oil and gas

The "Reserves" colouring of the Crude oil and Natural gas pages rests on one column of one list each, both in
Wikipedia, which is accepted for now; the EIA file still has no proved-reserves series for either, and the test that
repeats the search stays as it is. The two columns are read from the saved pages of the articles by
`pipeline/commodities/read_reserves.py`, which makes no request: the pages of this cache were fetched once, on
2 December 2026, after the site's robots file, and a refresh starts from the two pages saved by a person in a browser
(`docs/UPDATING.md`); the reader writes `pipeline/cache/reserves_oil_gas.json`. The cache holds the revision id of each
page and the date of that revision, the date the pages were read (`--read`), the unit, the year, and a row per country
with its figure; `build_commodities.py` reads that cache and nothing else, so that a build needs neither the pages nor
`raw/`. The weekly freshness check opens one issue, without any request, once that date is more than 396 days old.

- **Crude oil**: the column headed "OPEC" of the table "Proven reserves (millions of barrels)". The column's own
  reference is the 2025 edition of OPEC's Annual Statistical Bulletin; the page does not print a year for the figures,
  so the table says 2024, the year before the edition, and the cache records that this year is inferred from the
  edition. The figure is in millions of barrels on the page and in billion barrels (Gbbl) on the atlas page: that is a
  change of prefix (a division by 1,000), not an Atlas conversion. The column carries the note "Excludes oil sands".
- **Natural gas**: the column headed "U.S. EIA (2021)" of the table "Proven reserves (in billions of cubic metres)",
  in billion cubic metres as the page gives them. The year, 2021, is the one the column's heading gives. The column's
  own reference is the EIA's International Energy Statistics as retrieved on 17 January 2019, which is the article's
  reference and not a reading by the atlas of that file; the EIA file the atlas uses has no such series.
- **Canada's oil**: the OPEC column leaves out oil sands (its note says "Excludes oil sands"), so its figure for
  Canada (4.344 Gbbl) is not Canada's reserves as the atlas would show them. The cache keeps it; the Crude oil table does not show it
  (`LEFT_OUT` in `build_commodities.py`, with its reason), the note of the table says so, and the map leaves Canada
  uncoloured under "Reserves" for crude oil. The Natural gas table keeps Canada. The reader refuses the page if the
  column's note no longer says oil sands, so a change of the column is looked at by a person.
- **World totals**: the oil table's world figure is the line the page gives for the column. The page's gas world
  line is of another year than the column and is kept in the cache only as `worldPublished` and never used; the gas world
  figure of the page is the sum of the rows listed, and the note of the table says that it is a sum and not a
  published total. A country not in the list adds nothing to it.
- **Years of production are not computed**: the reserves of these two tables and the production of the pages come
  from different series (for crude oil the reserves are in billion barrels and the production in thousand barrels
  a day; for natural gas both are EIA figures in billion cubic metres, but the reserves are the article's column and of
  another year than the production the atlas reads in the EIA file), so no ratio is formed. The country pages show the figure, its unit, its year and its share
  of the world total, and the rule of the profile builder that computes years of production only where both lines
  are the same source and unit leaves these two lines without one (a test asserts it).
- **No permission**: the two registry entries (`wikipedia-reserves-oil`, `wikipedia-reserves-gas`) quote the licence of
  the article text (CC BY-SA 4.0, the entry `wikipedia`) and name the revision read, but end "(terms to be confirmed)":
  the figures are those of OPEC and the EIA, whose terms the atlas has not read, so neither entry is a permission for a
  CSV download (`licenceAllows` is false, a test calls it) and the static pages print no tile for them. The words of
  the notes and labels are the atlas's own and a test checks that they share no run of more than five words with the
  saved articles.
- **The better table**: BGR's table by country is cleaner than these two columns, but its pages state no terms of reuse
  for the tables, and the atlas asks nobody for a permission. These two columns are a choice made without the owner,
  listed in PROGRESS.md under "Choices made without the owner".

### LNG capacity by country

The LNG page carries four folded tables of nameplate capacity by country, in million tonnes a year (Mtpa): liquefaction and regasification,
each for the units that Global Energy Monitor lists as operating and for those it lists as under construction. They are summed by the atlas
from the unit rows of the workbook "LNG terminals" of the Global Gas Infrastructure Tracker (October 2026 release; the file is dated 25
November 2026 and was downloaded by the owner by hand on 1 December 2026), and are adapted material under CC BY 4.0: the registry entry
`gem-ggit-lng` quotes the sentence of the workbook's About sheet that gives the licence and the citation Global Energy Monitor asks for, and
the note of each table says "data adapted".

- **What is summed.** For one kind of facility (`export`, which is liquefaction, or `import`, which is regasification) and one status (GEM's own
  words, "operating" and "construction"), the column `CapacityinMtpa` of the unit rows, by country. That column is GEM's own conversion into
  Mtpa of a capacity it publishes in another unit (bcm a year, million cubic feet a day); the atlas takes it as given. A unit of another
  status (proposed, shelved, cancelled, idled, mothballed, retired) is never counted, and the tables show no start year: GEM's start years
  are its latest plans, not dates. "Construction" does not say that a final investment decision has been taken: the note of a construction table counts the units that make its rows by GEM's `FIDStatus` (FID, Pre-FID, which is a decision not yet taken, or no information), and that note and the note of the country's row name the Pre-FID ones, or give their total when there are more than three.
- **A capacity, not output or exports.** The tables are nameplate capacity; the notes of the page say so, and the page's note on production
  says that liquefaction output is not in the loaded sources. There is no utilisation (output over capacity): the page holds no production table, and the nameplate
  of October 2026 and the customs tonnes of a past year do not share a year or a basis.
- **Units that give no figure.** A unit with no capacity figure in the workbook adds nothing, and a country that has some is a floor: its row carries ≥
  on the page and, in its mouse-over, "at least" and how many units give no figure (the CSV note column and the country-page line say it in words), and the note of the table gives the total, counted from the extract (1 operating liquefaction
  unit, 11 operating and 5 under construction regasification units, none under construction for liquefaction, in this release). The note also names the countries that are left with no row, either because the units they have give no figure or because the capacity of one is above 0 in the workbook's own unit and 0 in the Mtpa column. A unit
  whose capacity is 0 in that column enters no table. The workbook's name for a place that is not in the atlas's list of countries (Gibraltar: 0.1 Mtpa of
  operating regasification) is not added and is not an error: the note of the table says how much capacity it leaves out. A name that is
  neither in the list, nor in the table of four aliases (Antigua and Barbuda, Dominican Republic, Republic of the Congo, Türkiye), nor in the
  list of places left out stops the build, so that a country is never lost silently.
- **World totals.** The world figure of each table is the sum of its rows (527.43 Mtpa of liquefaction in operation in 24 countries and 265.49
  under construction in 14; 1,198.32 Mtpa of regasification in operation in 50 countries and 222.35 under construction in 21, in this release).
  It is GEM's count by country, not an industry total, and no industry report's capacity figure is cited beside it: the capacities of the GIIGNL
  report are not among the figures the page cites.
- **GEM's "operating" and the atlas's own layer.** GEM's statuses are its own, and each unit was last researched on the date GEM gives (the
  note of a table gives the earliest and the latest). A unit GEM lists as operating may be damaged or idle. The atlas's hand-made layer of
  LNG terminals (`data/infrastructure/lng.geojson`) records some assets as `damaged` or `suspended` with a date; for every such asset of a country
  whose GEM capacity is counted as operating, of the same kind (a liquefaction table reads the export assets, a regasification table the import
  assets), the note says "{country}: {asset} is marked {status} on the atlas's map of LNG terminals ({date}), and the country's figure counts the units that GEM lists as
  operating, which the atlas does not match to that terminal". The assets of one country that share a status and its date are named together in one sentence
  ("... are marked {status} ... does not match to those terminals"). The same sentence, without the country's name, is the note of that country's operating row, and so of its line on the country page. The statuses and dates are read from the layer at build time. The atlas never
  matches a GEM unit to an asset: the sentence names the layer's assets, says only that the country's figure counts the units GEM
  lists as operating, and does not say in its own voice that any unit, or any unit of those assets, operates.
- **Files.** `pipeline/infrastructure/gem_lng.py` reads the workbook and writes the tracked extract (`pipeline/cache/gem_lng_units.csv.gz`,
  `gem_lng_meta.json`: see section 11); `build_commodities.py` (`lng_capacity_tables`) reads the extract and the atlas's layer and nothing else,
  so a build on GitHub, which has no `raw/`, gives the same tables. The title and the year of the tables ("Oct 2026") are read from the meta
  file. The country profiles take the four tables as lines "Liquefaction capacity (operating)", "Regasification capacity (construction)" and so on
  in their "capacity" section (the share of the world total and the rank among the countries of the table); the series by year of
  the pages draws none for them (a table of one release has no past year). There the two lines of one kind (liquefaction or regasification) stand together, the operating one first, at the place that the operating line's share gives them.
- **The share of customs tonnage.** The head sentence of the customs caveat of the LNG page now says what share the customs world total is of the
  industry total of the same year: customs tonnage divided by the GIIGNL world-trade figure of that year, both of which the page already cites
  (an Atlas calc, to the whole percent: 91% of the 406 Mt of 2024 in this release). It is written only when a GIIGNL row of the year exists in
  the reference list of the builder, and no GIIGNL figure is added by it.
- **What is not done.** No utilisation, no start year, no point on the map and no status filter (the extract keeps every status, so that the
  terminals could be drawn from it), no GIIGNL capacity, no figure of spot and short-term trade.

### Products by country

The Refined products page carries a folded table "Products by country": the oil demand of the 25 largest consuming countries and of the world, split
by product, in thousand barrels a day (kb/d), as EIA's International Energy Data gives it (annual series; 2025 in this release, the latest year in which
every series of the table has a value). It sits in its own file, `data/commodities/products/refined-products.json`, which the page reads when it opens
and no other page asks for; the block is built by `pipeline/commodities/oil_products.py`, which `build_commodities.py` calls, and which also runs alone
(`.venv/bin/python -I pipeline/commodities/oil_products.py`) with neither `raw/` nor the network: run alone without `raw/`, it keeps the block
already written. The monthly job (`.github/workflows/update-annual.yml`) no longer downloads EIA's file (the EIA's site refuses the update jobs since 22 December 2026):
when another of its sources changed or the last run of the step failed, it runs `build_commodities.py`, which builds the block again from the last file read;
its year is the latest in which every series of the table has a value.

- **The series.** One EIA series for each column: motor gasoline (62-2), gas oil and diesel (65-2), fuel oil (66-2), LPG (67-2), other products
  (68-2) and the total, "petroleum and other liquids" consumption (5-2). The column "Jet fuel and kerosene" is the sum of two EIA series, jet fuel (63-2)
  and kerosene (64-2); a country that reports one of them only shows that one (Mexico reports jet fuel and no kerosene, and its figure is the jet
  fuel). No conversion is made: the unit is EIA's. The file lists the series of each column (`series`) and the page prints the same count.
- **A country row is kept when its products add up.** The products of a row must add up to its total within 0.5% (the series are rounded and a country
  may leave a product out); a row that disagrees by more is left out and the build warns. None is left out in this release. The tolerance is an Atlas
  assumption, and the validator holds every row, and the world, to it again. A product with no series for a country is printed "no figure", never zero.
- **A figure of zero or less is no figure.** The builder reads the countries with the helper that the other EIA tables use, which drops a value of
  zero or less. EIA's kerosene series for Germany is slightly negative in the latest year (-0.07 kb/d; EIA does not say why), so the Germany row shows
  its jet fuel (192.6 kb/d) without that term, which the CSV file and the cell's title say on the row. The figure is the series' own value, not one the atlas changed.
- **The world is EIA's own.** The world row is EIA's world figure of each series (the sum of the two for jet fuel and kerosene), never the sum of the
  25 rows: the rows together are 84,501.0 kb/d of the world's 104,800.5 kb/d of total demand in this release. The world products add up to the total
  within the same 0.5%.
- **Naphtha has no column.** EIA has no series for naphtha; where it is counted, EIA does not say, and the note of the table says that EIA does not
  say what "other" holds.
- **Clean and dirty are the atlas's grouping.** The file says "Atlas grouping" and the page says it too: clean is motor gasoline, jet fuel and
  kerosene, and gas oil and diesel; dirty is fuel oil; naphtha, LPG and other products are in neither group. The grouping rests on no source: no sentence
  of a source is quoted for it, and it is not a figure of EIA. The "clean share" column is an Atlas calc: gasoline plus jet fuel and kerosene plus gas
  oil and diesel, over those three and fuel oil, in per cent to one decimal. Naphtha, LPG and other products are not counted, and the share is "no
  figure" when a term is missing or the denominator is zero. It is not the share of the clean products in the total demand, and the sentence under the table says so in words (clean against
  clean and fuel oil), so that the base is read on a phone, where a title cannot be seen.
- **Demand, not trade.** The table is consumption. It does not give what a country produces, refines or exports by product, and no ratio of demand to
  the customs tonnes of the page is formed: the units, the years and the publishers differ. The customs flows of the page remain one commodity (HS 2710)
  and the notes of the page say so.
- **The CSV of the table.** `downloadProducts` writes one row for each country (and the world) and each column, with the unit, the year, a note "no
  figure in the EIA file" where a product has none, the note that the jet column is two EIA series added (on every row of that column), the table's own
  note on the rows of the world, and the source and licence columns that the other tables' downloads carry; the clean share is not a line, being the
  atlas's own ratio and not a figure of the EIA file; the button follows
  the same rule as theirs (the registry entry `eia-intl`), and no new permission is added.
- **Narrow screens.** In the detail panel of a small screen the LPG and Other columns are hidden; a line under the table says that they are in the total
  and in the CSV file, the Total cell's title lists every figure of the row, and the CSV holds them all.

### United States crude, by customs district

The row of the United States in the exports table of the Crude oil page carries a note on where the crude leaves, from the U.S. Census Bureau's export detail
file (registry entry `census-exports`, which names the file and its year). `pipeline/trade/us_crude_districts.py` reads it by hand, once for each December
release (`docs/UPDATING.md`), and writes `pipeline/cache/us_crude_districts.json`; `build_commodities.py` reads that cache and nothing else, so that a build needs
no file of the Bureau, and a missing or unreadable cache leaves the row as it is.

- **A district is not a port.** The file's unit is the customs district (Houston-Galveston, Port Arthur, New Orleans and the others, with the names of the file's own list),
  not a port. The Bureau's list of districts and ports (Schedule D, read on 30 December 2026) puts the port of Corpus Christi in the Houston-Galveston district.
  The atlas loads United States crude at Corpus Christi in its lanes, a choice of its own that these shares neither confirm nor contradict, and
  the note says so; no lane, flow, total or rank changes.
- **The unit is the barrel.** The quantity of the file is "quantity 1" of the Schedule B codes that start 2709 (crude petroleum), in barrels (the reader checks the unit of
  every such code in the file's concordance and writes nothing if it is not the barrel). The atlas's barrels per tonne is not applied: the note gives shares and the
  total in million barrels, and no tonnage.
- **December records only.** A record of December holds in its year-to-date fields the calendar year; a record of another month holds a part of it and is never added.
  The reader takes the positions of the fields from the layout file that comes with the data (`QTY1_YR`, the year-to-date quantity) and refuses a layout that has no
  such field or a file whose December records are of two years. It sums every record of the codes, whether the file marks it as a domestic export or as the export of foreign
  goods, and keeps every district with a positive quantity, largest first.
- **What the note does not say.** No value in dollars and no shipping weight is read or kept (the cache has neither), so the note is about quantity and says
  nothing of value or of the share that goes by vessel, and a district on a land border is a district like another. The shares are
  Atlas calc: an estimate of the atlas's own made from the Bureau's quantities, under its Public-Use Statement, which asks that the Bureau be cited as the source of the
  original data; no row of the file is printed or offered.

### Coal by type, by port and by rank

The Thermal coal page and the Metallurgical coal page carry folded blocks that give thermal and metallurgical coal side by side: "Coal exports by type",
"Thermal and metallurgical coal by pair", "Coal exported by port" and, on the Thermal coal page only, "Production by rank". They are read from one file,
`data/commodities/coal/blocks.json`, which `pipeline/commodities/coal_blocks.py` writes in the run of `build_commodities.py` and which a coal page loads when it
opens (no other page asks for it). The file names the years it was built from (`inputs`). A block that cannot be built is left out of a first file; when the file
exists, one block that cannot be built keeps the whole file as it is, and the build prints one warning and goes on. The flows, lanes and routes of both pages,
the customs group `coal` and the tables of the pages do not change, and no figure of these blocks is subtracted from a customs figure.

- **By type.** The 14 largest exporters of all coal in EIA International's own report, with the metallurgical coal each reports. EIA has no thermal series: the
  thermal coal of a row is its all coal minus its metallurgical coal, country by country (Atlas calc), as the thermal coal tables of the page are made. A country with
  no metallurgical series has no metallurgical coal in the file, and a metallurgical figure above the total leaves no thermal coal (set to 0, as in those tables).
  The share of a row is its metallurgical coal as a share of the exporter's own coal; it is not a share of any pair. The split is the exporter's own report: no source
  the atlas has read splits the coal of Russia, Canada, Mongolia, Mozambique or Colombia by destination, so those exporters are in this block and not in the next.
- **By pair.** Three groups, each with its own source, year, definition and rows: Australia as a whole (calendar year; table 41 of the Australian Government's Resources
  and Energy Quarterly, five principal markets for each of the two coals, as the table gives them), the United States (EIA's file of exports as declared: steam coal and
  coal of rank metallurgical, by destination country) and Queensland (the producers' sales to export, by destination as the file gives it). The three count differently
  and are never added to one another: the page prints no total across the groups and no key of the file adds one. A destination of the United States and of Queensland
  is listed from 0.5 Mt of either kind (an atlas choice, as the floor of a lane); a kind the source has no row for is a dash, never a zero. Under the Australian group
  the page prints one comparison with customs data, written from the numbers: for how many of the five markets the Department's two figures, added, are within 2% of
  the customs record of all coal of the same pair on the Thermal coal page (an atlas choice of tolerance). The count and its word are computed, and a market with no
  customs row on the page says so. A second sentence reads EIA's metallurgical coal exports of Australia and the Department's, in the same year, with the total of all
  coal each gives, and says that the atlas does not explain the difference.
- **By port.** Queensland by port of loading as the file names the ports, and the United States by customs district (the five largest, then one row for the others
  with their number), each with thermal coal, metallurgical coal and the two together. The file names Hay Point and Dalrymple Bay as two ports and the table keeps
  two rows, while the map draws one port for the two. No file read gives a port by destination. New South Wales has no figure in this table: the Port of
  Newcastle's monthly reports give no split by type and no page read states terms of reuse, so the block says so and links the reports; the atlas prints no Newcastle
  or Port Kembla tonnage. A customs district is not a port.
- **By rank.** The ten largest producers of all coal and the world, with the ranks EIA publishes for each country (anthracite, bituminous coal, subbituminous coal,
  lignite and metallurgical coal), in the latest year in which EIA gives all of them. A rank that EIA gives as zero, or does not give for the country, is a dash. The five ranks add up to the
  production of all coal within 0.5% (an atlas check); a row that does not carries a note with its own sum and is never altered. Under the block, the quoted grades of the
  two priced coals are the first sentences of the definitions of their series in the price file, read from it and credited to the World Bank Pink Sheet.
- **The Department's workbook.** `pipeline/trade/aus_req_coal.py` reads table 41 of the workbook the LNG table reads (`aus_req_lng.py`, where the attribution line, the
  address and the edition are typed once) into `pipeline/cache/aus_req_coal.json`: the latest calendar year of the blocks "Metallurgical coal" and "Thermal coal", each a
  total and five fixed markets in Mt, and the table's own source line, which the block prints because the years of the table before 2022 come from a third party. The
  licence is the registry entry's (`disr-req`). The script stops when the About sheet no longer gives the attribution line, a column of the header is a financial year, a
  block is missing, the label of a coal total carries a footnote letter (a letter marks an estimate, and none of the coal rows carries one: the page does not call them
  estimates), a row is not in Mt, a block has not five markets, or a total is smaller than the sum of its five markets. The workbook is downloaded by hand and read by no
  scheduled job; without it the script leaves the cache as it is. The table is a table of calendar years, not a monthly one.
- **Limits.** The Department's table has five markets for each coal, and Queensland's sales are those of Queensland only. Russia, Canada, Mongolia, Mozambique and
  Colombia have no pair by destination in any source read; their coal is in the customs flows of the Thermal coal page, all types together.

### US export inspections

The block "US export inspections" is folded on the wheat, corn, soybeans and sorghum pages, below the lanes, the country tables and the main flows. It
shows the weekly inspections of grain for export that the Federal Grain Inspection Service certifies (what the counts are, and how the files are read, is in section 23), as a running total
of the marketing year in million tonnes, drawn against the year before and against the average of earlier years, beside the USDA's number for the year. It is read from
`data/commodities/pace/<page>.json` (thousand tonnes) and from the page's own history file, and the file of the pace is asked for only when one of the four pages opens.
The code is `web/src/lib/pace.ts` (pure functions) and `web/src/components/PaceBlock.tsx`.

- **The curves.** Week *i* of a year is the *i*-th Thursday from the year's first week, and the earlier years are drawn at the same week number, not on the same date, so that the
  curves of years that begin on different days of the week lie one over the other. A week with no inspection adds 0 to the running total, which then stands still. The year drawn is
  the newest one of the file; the year before it is the one listed just before.
- **The average.** The mean, at each week number, of the running totals of the complete years (`done`) before the newest, at most the latest five of them. It is drawn only when at
  least three such years have the week, and is absent otherwise: a mean of one or two years is not offered as an average. The label counts the years it used. Both numbers, five and three, are the
  atlas's choices, not a rule of the USDA's, and are written once in `pace.ts`.
- **The USDA's number.** The USDA's exports of the United States for the marketing year, as the Production, Supply and Distribution database gives them in the page's history file
  (`exports`, `USA`, in million tonnes), found by the label of the year ("2026/27") and never by the position or by the kind of a figure. It is drawn as a flat line, named by the kind the history file gives it (the USDA's
  forecast for a year it still forecasts, its estimate for the year it has estimated, its latest figure when the file gives no kind), with the month of the report that the page's balance gives for that year. A year the
  history file does not hold has no line, no share and no headline percentage: the block then says so and shows the tonnes only.
- **The share.** The share of a year is that year's own running total at the week, over that year's own number of the USDA; the share of the average is the mean of the shares of the years
  of the average, not the average divided by the newest year's number. The headline of the folded block reads "to <Thursday>: <share>% of the USDA forecast" (or "estimate"); without a number it gives the tonnes.
- **The calibration.** One sentence under the table sets the whole of the latest complete year's inspections against the USDA's number for that year, as a per cent and in million tonnes. It is a computed fact of
  two series that count different things (certificates of inspection, and the USDA's exports), not a claim that one measures the other; the gap is shown so that the reader can judge how far the
  inspections stand for the exports.
- **The months.** The strip under the table gives the share of each calendar month in a year's inspections: the mean over the five latest complete calendar years of the atlas's monthly sums,
  as the pace file holds it. It is derived by the atlas from the dates of the certificates, says so in its title, and describes when certificates were dated, not a harvest or a loading calendar.
- **For assistive technology.** The image of the chart is named by the series it draws and the years it compares, and says that the earlier years are drawn at the same week number. It has no summary paragraph,
  which would date the values of the earlier years with this year's dates; it carries instead the hidden table of every week (with this year's Thursday as its date) whose Note column gives the week number, and the
  table under the chart gives the figures of the latest week in text. A note under the chart says that the earlier years are drawn under this year's dates.
- **What it is not.** The counts are called inspections, never exports, shipments or sales: a certificate is not a loading, and the files do not say what every service type means. The block shows no row of the files,
  no destination, no port and no carrier, and offers neither a CSV file nor a citation of a table: the registry entry `usda-fgis` says "terms to be confirmed" (the AMS web site says its information may be
  distributed or copied, and the atlas reads that as covering this publication; no page read confirms it), so the licence rule gives no download of these figures. The credit the AMS asks for stands under the block, with the
  USDA's own line for the number it is set against.

## 11. Infrastructure layer

The mines, smelters, ports, storage hubs, fields, refineries, LNG terminals and pipelines of
`data/infrastructure/` are a sample, not an inventory: each asset was picked by hand because it
is large, well known or needed to read a flow, except the ports that the lanes name and that `pipeline/infrastructure/lane_ports.py` adds by rule (see **Ports of the lanes** below), and an absent asset means nothing about whether it
exists. No script rebuilds the files; that one only appends those ports and the `engine` codes of existing ports. Capacity (nameplate) and output (a measured figure of a year)
are separate fields, each with its own year; a figure whose source gives no year is shown with the
year the page was read, as such ("Wikipedia · read 2026"), never as the year of the figure. The status of an asset is "operating" only when a dated page says it runs, and
"not stated" when no page read says so; it is never assumed. The rules, units and sources are in
[`pipeline/infrastructure/README.md`](pipeline/infrastructure/README.md).

Ports. Most ports that the hand-written freight routes name are assets (Boke, Guinea, stands for the river
terminals of a region and is none). Each port carries the code of the same place in the trade engine (`locode`), so a route
port, a lane port and the asset are one place: the route page links its ports to their pages, and a port's page
lists the routes that name it and the largest lanes that load or discharge there, five at most (the page says so when it lists five). The page of a place that is several ports of the
engine (`engine`: Los Angeles and Long Beach, New York and Newark, Hampton Roads, Rotterdam) lists the largest lanes of all of them (`assets` of `data/freight/ports.json`). The generated routes name the
ports of the trade engine, in its spellings ("Pusan", "Odessa"): the alias table of
`pipeline/infrastructure/route_assets.py` links them to the asset; a port of a generated route that is no asset
links to the largest lane through it of a commodity the route carries (a steel route does not open a coal lane),
and a port that is neither, or that has no such lane, stays plain text. Positions
come from the IMF PortWatch ports database (IMF terms of use; no vessel count or traffic figure is taken from it: the port traffic
of a port's page comes from the daily table, section 5), or,
for a place it does not list, from OpenStreetMap or Wikipedia; a database point stands for the whole port, so a port
of several terminals is marked "Approximate location", and only a single terminal is placed on its site. A port's
commodities rest on a page read (its own page, or an article named in its note) or on a route or lane of the atlas
that uses it for that cargo: a database that gives a position states no cargo. A throughput or capacity is entered
only from a page read; outside the United States, a terminal's capacity is the operator's or the page's figure, and
its `n` says so.

Largest class by the published limits (Atlas estimate). Where a page gives the limits of a port (the deepest
berth, or the largest ship by draught, length, beam or deadweight), `pipeline/infrastructure/port_limits.py`
derives the class of `pipeline/freight/vessel_classes.json` that each segment of the port (dry bulk, tankers, gas)
can take, with two rules that the page of the port shows with their basis. (1) By deadweight: the class whose size
band (`size.min` to `size.max`, in dwt) holds the port's deadweight limit; above the band of the largest class of the
segment, that class "or larger"; not above the smallest band, no class. Where bands overlap (Newcastlemax lies across
the Capesize and VLOC bands; Aframax and LR2 share one) the widest band stands for the class, so a nested class is
never chosen. (2) By dimensions: when the page gives a draught, a length or a beam, the largest class whose standard
vessel (`std`) is no larger in every one of those dimensions that both give; a class whose standard vessel has none of
them is not compared, and the note names it. A class not compared whose size lies between the class found and the
next larger class ruled out (Panamax between Ultramax and Kamsarmax) is named beside the class found ("Ultramax or
Panamax"), since nothing rules it out. When the two rules give the same class, or only one applies, the page
shows that class and its basis; when they differ it shows both with their basis ("By deadweight: VLOC. By the 14 m
draught: Ultramax.") and no single class. No class comes from a depth alone: a class needs a deadweight, a length or
a beam, and a channel or berth depth is shown as a limit ("Depth") that can only rule a class out. A limit stated
for one kind of berth (an oil berth) is compared for that segment only; only the page's maximum is a limit, never a
stated minimum; and where the page itself names the class the berths take ("for Capesize ships"), the class is that
statement. The result is never presented as the port's own statement: a larger ship may call part-laden, with the
tide or at another berth.

World Port Index (port panel). The page of a port carries a block "World Port Index" when the atlas matched the port to
a row of Publication 150 of the US National Geospatial-Intelligence Agency (NGA, as the page names it). The block prints the
publication's own figures, in its own words and under its own source ("World Port Index (Pub. 150), NGA", with a link,
and the month the atlas read the file): the depth of the channel, of the anchorage, of the cargo pier and of the oil
terminal, and of the LNG terminal where there is one; the largest vessel the publication states for the port (length,
beam, draught) and, where it states one, for its offshore berths; the tidal range; the class and type of harbour; and
whether pilotage is compulsory and the tide restricts the entrance. A figure the file does not state has no row. These are
not Atlas estimates and carry no such label. A person took the file (a CSV of 3,807 rows and 109 columns) on 24 November 2026 from the
Internet Archive's copy, captured on 29 September 2026, of the publisher's download address, because the publisher's site was
in maintenance; no script downloads it and no scheduled job reads it. The atlas keeps 23 of the 109
columns, for the ports that match, in `pipeline/cache/wpi_ports.csv`, and the file the site reads,
`data/infrastructure/wpi.json`, is built from that cache alone. The file holds neither an edition nor a date inside it: the copy read was
captured on 29 September 2026, and the page's source line says so ("Internet Archive copy of 29 Sep 2026"), which is not the
date of the figures (Assumption A6). The terms of use of the file are not settled, and no terms of the Internet Archive's own
for it were read (`NOTICE.md`): the block gives the publication's name, the entry's name and number and a link, offers no
download of the figures, and is a choice made without the owner, listed in `PROGRESS.md`.

The match. Each of the 304 ports of the atlas is compared with the rows of the file when `extract_wpi.py` reads it, and a match is sure in two cases.
By code: exactly one row carries the port's UN/LOCODE, the code's country is the port's, the row lies within 15 km of the
atlas point, and its name shares a form with the atlas name or it lies within 10 km. By name: no row carries the code and
exactly one row of the same country has a main or alternate name equal to the atlas name within 15 km. Either way the
match is sure only if no other row of the same country lies nearer to the atlas point than the matched row by more than
2 km: a port of several terminals, a city harbour and its terminal rows, would otherwise take the figures of the wrong
entry. Doubtful, and never shown: a code that several rows share, a row of another country, a row too far, a name that
several rows carry or that is found between 15 and 40 km away, a nearer row, a match by name when another row of the same
country carries an equal name within 60 km (the atlas's Forcados terminal is an offshore crude terminal; the file has a river
port Forcados 9.1 km away and a row Forcados Oil Terminal 27.5 km away, which carry the same name once its stop words are
dropped, so the row found by name may be either and neither is shown), or a row within 10 km with no code or name in common. The distances are constants of `pipeline/infrastructure/extract_wpi.py`; the meta file
`pipeline/cache/wpi_meta.json` writes them with the counts, the reason of every doubtful port and the farthest match kept
and the nearest refused for its distance, which is how the radius by code was chosen. Of the 304 ports, 238 have an entry
(211 by code, 22 by name and 5 by review), 43 are doubtful, 23 have no match and 0, added since the file was read, have not been looked for; the 66 without an entry have no block
and nothing in its place. A port added to the atlas waits for the file (`pending` of the meta file), which is not in the repository. On 30 December 2026 a person took the file again, this time from the publisher's own page ("World Port Index CSV"):
it is the same as the copy of the Internet Archive, byte for byte, and the ports added since November were compared with it. Among the doubtful, 10 ports have another row of their country nearer to the atlas point than the
matched one. A short table of the extractor, written by a person who opened the two rows, promotes a doubtful match or
holds a sure one, each with a sentence that says why (Assumption A7); nothing is promoted without it. A sure match is the
same place, not necessarily the same scope of berths, which is why the block names the entry (its name and number).

Depths. The publication does not give a depth in metres: it gives a band. Its own words, from the explanation of the data
columns of the twenty-sixth edition (2017): "Depth information is generalized into 5-foot units, with the equivalents in
meters" and "Depths refer to chart datum"; a code "means a least depth of 31 feet (9.5 meters) or greater, but not as
great as 36 feet (11.0 meters)". What each depth is: for the channel, "The controlling depth of the principal or deepest
channel at chart datum is given"; for the anchorage, "the least depth in the best or principal anchorage"; for the cargo
pier, "The greatest depth at chart datum alongside the respective wharf/pier is given", the deepest pier where there are
several; for the oil terminal, "The greatest depth at chart datum will be shown"; for the LNG terminal, the
same words ("The greatest depth at chart datum will be shown": sub-item e of item 11, whose lead sentence names the four
other depths only, and the printed table of that edition has no LNG column). The LNG depths of the file are not on the
key's grid (one of the 22 the file gives sits on a floor of the key, against 88 to 92 in a hundred of each of the four other
depths): the page prints them as the file gives them, never as a band. For the four depths, the page prints a
value that is the lower edge of a band of the key as that band ("14.0 to 15.2 m"), the top band, which has no upper edge,
as "23.2 m or more", and a value off the edges as it is given ("16.1 m"); it never prints a zero. The sixteen bands are
typed once, in `web/src/lib/wpi.ts`, with the address of the archived copy of the publication they were read in and the
date. That sentence on chart datum belongs here, not on the page.

Assumptions of the block. The atlas names them as such; none is a figure of a source.
- **A1.** A value of 0.0 in the file means "not stated", never a measured zero; the key's lowest band (0 to 1.5 m) has
  the same look, so a depth of that band is never printed either.
- **A2.** The key read is the twenty-sixth edition's (2017), an archived copy of the publication. The edition of the CSV
  is not stated. Most of its depths sit on the lower edges of that key, with a heap on the top band, which is evidence
  that it is the same key and not proof (`web/scripts/wpi.test.mjs` counts them); a value off the edges is a newer,
  finer figure.
- **A3.** The maximum vessel columns are limits the publication states for a berth or the port, on a basis and a date
  that the file does not give. They are printed as stated and never turned into a class (see below).
- **A4.** A match by code or by name is the same place, not the same scope: the atlas port may be a group of terminals
  and the entry one harbour or one terminal. The entry's own name is printed so that the difference stays visible.
- **A5.** An oil terminal depth above 100 m is the water depth of an offshore field terminal. No ceiling is applied to
  the figures; none of the published entries has such a depth.
- **A6.** The day the Internet Archive captured the address the file is a copy of stands for the date, since the file has none;
  for a file taken from the publisher itself it would be the month the atlas read it ("read November 2026"). When an edition is
  typed in the extractor, the page prints it in the name of the source.
- **A7.** The review table is a person's judgment, recorded with a reason; it is not computed.

A plausibility check on the maximum vessel. A port's maximum vessel, or its offshore one, is left out when its beam is
more than 40% of its length or more than 70 m, when a beam is given with no length to compare it with, or when its draught
is more than 25% of its length: it holds back the maximum vessel of 8 ports, listed with the group and the reason in the meta
file (`held_vessel`), and their depths stay; a port's berth figures and its offshore figures are judged apart (Tema's offshore
berths, a 275 m length with a 275 m draught, are held and its berth figures stay). The 25% is read from the file: of the
846 groups of its rows that give a length and a draught, the median is 0.049 of the length and the largest is 0.182 apart from
Tema's 1.00 (the meta file's `rule_basis` has them). It is a check on the publication's figures, not an estimate: the atlas
does not correct a figure that passes it, and some figures that pass it disagree with others of the same entry. In 7 ports a
maximum vessel's draught is above the deepest depth printed for the port plus its tidal range (the upper edge of a band
counts as printed; the top band has none), and the page shows them as the publication gives them.

Two sources side by side. A port that also has "Limits" (the page the atlas cites, Wikipedia) shows the two blocks one
under the other, each under its own source, never merged, averaged or reconciled, and with no sentence about which is
right. They differ because they measure different things and sometimes different places. The page of Port Hedland gives
a draft depth of 19.8 m (an infobox figure); the file gives a controlling channel depth, the band 14.0 to 15.2 m, and
the draught of the largest vessel its entry states. The limits of Rotterdam are those of an ore quay of the Maasvlakte;
the file's row named Rotterdam is the city harbour, far from the atlas point, and Europoort and Hoek van Holland are
other rows nearer to it, so the atlas shows no entry for Rotterdam. A difference of measure or of scope is not a
contradiction between two sources.

No class from this publication. The "Largest class" line under "Limits" is derived from the page's limits only, and
no class is derived from the World Port Index in this release: its depths are bands, and a depth alone gives no class;
its maximum vessel figures are limits of unknown basis, and applying the rule above to them gave classes that
contradict the page's for most of the ports that have both. Whether to derive one is a question for the owner, in `PROGRESS.md`.

**Ports of the lanes.** A port that the lanes name and the atlas has no page for is added to the infrastructure layer by
`pipeline/infrastructure/lane_ports.py` (`--report` prints the plan and writes nothing; `--apply` inserts it into
`data/infrastructure/ports.geojson`). A port of `data/freight/ports.json` that no asset holds, by its `locode` or by an `engine` code, is considered when its
pair-end tonnage (each row of a pairs file counted at both of its ends) is at least `THRESHOLD_KT`, 10,000 kt or 10 Mt. That threshold is an assumption of
the Atlas, not a figure of a source, and the tonnage is measured on the pairs files of 2024, so it is a size of the port in the atlas's lanes and not the
port's own traffic. The page of such a port takes its position and its `url` from the IMF PortWatch ports table that the repository already holds
(`pipeline/cache/portwatch_ports.csv`), by the pairing rule of `portwatch_pairs.py` described above: a `port` row of the port's own country, at most 15 km from
the point of the trade engine, that has the port's UN/LOCODE (R1) or an equal name once normalised (R2), and that no asset and no larger port of the plan
holds. A port with no PortWatch row within 15 km gets no page: no position is taken from the routing table and none is typed. A reviewed table,
`pipeline/infrastructure/lane_ports_review.json`, with a sentence for each entry, does three things the rule does not: it pairs a port with a row (for
example Sabine with the row Sabine Pass), it adds the engine's code to an existing asset as an `engine` code where the lanes name a part of a place that the
asset covers (Newark for New York-New Jersey, Europoort for Rotterdam), and it holds a port back with the reason it has no page. The commodity pages
(`k`) of a new port are those of the customs groups that name it in the lanes, at most three, through a table of the review file with a sentence per group
that follows `LANE_GROUPS` of the commodity pages. The note of a new port says where its position comes from. A port added this way follows the lanes: its commodities are
rewritten when its lanes change. When no lane and no pair names it any more, a person decides: a main port of its country stays, written by hand with a page that names its cargo, and another one leaves, with the reason in the
review file (the owner's rule of 30 December 2026). The first run, on 9 December 2026, added 83 ports and 6 aliases. The run of 29 December 2026, after the
ports of the lanes were read again on their own pages (section 3), added 23, all by the rule (21 by R1, 2 by R2), took out 5 (Helsinki, Pointe Noire, Samsun, Southampton and Thevenard) and gave 39 other commodities; the first four are main ports of their countries and came back on 30 December, written by hand, and Thevenard, a port of its region, did not. The run of 30 December 2026, after the imports of the United States were given the ports of the customs record, added Marcus Hook (by R1) and gave Long Beach to the page of Los Angeles / Long Beach; when the Emirates' sulphur was given its own port the same day, it left the page of Jebel Ali for that of Ruwais, written by hand. A second run that day, after the smaller
imports of the United States were given their ports too, added no port and four codes (the Louisiana Offshore Oil Port, Portland in Oregon, Roberts Bank and Maputo, which the atlas had pages for: a code of a page that exists holds at any
tonnage, the threshold is for new pages), and gave other commodities to Tampa, Puerto Quetzal and Tuapse. A third run, after the ports of South Africa's manganese were read again (section 3), added Port Elizabeth (by R1). 6 ports are held back,
and 19 are left undecided: 18 have no PortWatch row within 15 km that answers their code or their name (anchorages, offshore terminals, berths of one company), and the country of Gibraltar is not in `data/countries/index.json`.
On the pairs files of 2024, the pair-end tonnage that has a page is 91.52% of 16,800,225 kt, against 70.12% without these ports, and 85 of the 146 countries that have a lane have a port asset, against 58. What a
port added this way does not have, said once: no PortWatch id (the weekly job reads every port that has one, and these have none on purpose, so there is
no series and no block "Weekly port traffic"), no limits, no output, no capacity and no status other than "not stated". 89 of the 103 have
a World Port Index entry.

Storage hubs. Cushing (Oklahoma) and Mont Belvieu (Texas), the delivery points of the atlas's WTI and propane
prices, are assets of their own type. Cushing's figure is the EIA's working storage capacity of 31 March 2024, in
million barrels (`Mb`, a stock: it is never ranked with a flow).

### LNG terminals of Global Energy Monitor: the tracked extract

`pipeline/infrastructure/gem_lng.py` reads the sheet "LNG Terminals" of Global Energy Monitor's workbook (Global Gas Infrastructure Tracker, one row per
unit, every status) into `pipeline/cache/gem_lng_units.csv.gz`, and writes `pipeline/cache/gem_lng_meta.json` (the release, the file name and
its date, the day it was downloaded, its sha256, the citation, the licence and its address, the number of rows, the columns). Neither file is served
to the browser, and nothing in `data/infrastructure/` is written by the reader: the layer above stays hand-made, and the extract keeps every unit and status, so that the
terminals could be drawn from it as points without another download.

- **The columns** are 21 of the workbook's columns, by their own header names, in this order: `ProjectID`, `UnitID`, `Country/Area`, `Wiki`, `TerminalName`, `UnitName`,
  `FacilityType`, `Status`, `Capacity`, `CapacityUnits`, `CapacityinMtpa`, `ActualStartYear`, `LatestPlannedStartYear`, `ConstructionYear`, `StopYear`, `Latitude`,
  `Longitude`, `Accuracy`, `Floating`, `FIDStatus`, `LastUpdated`. They are the constant `COLUMNS`; a column missing from the header row stops the reader and
  names it. Values are as the workbook gives them (an empty cell stays empty; no zero is invented), in the workbook's order, UTF-8.
- **Every status is kept** (operating, construction, proposed, shelved, cancelled, retired, idled, mothballed), so that the extract serves more than
  the four tables.
- **No owner, parent, operator, other name, note or contact is kept.** The About sheet names a person and gives an address; the reader does not
  store, print or copy any cell of it. It looks only for three things: the sentence that gives the licence (Creative Commons Attribution 4.0 International),
  the recommended citation (its words are stored as `citation`) and the file creation date, and it writes nothing, saying which is
  missing, if one of them is, or if the release they name is not the constant `EXPECTED_RELEASE`. A test builds a small workbook with a contact cell and checks that
  no `@` and no cell of the sheet is in what is written.
- **The same workbook gives the same bytes**: no time stamp, a gzip header with a modification time of 0 and a fixed level, and the file is
  written through a temporary file. The day of the download is read from the name of the folder that holds the workbook (a day, `raw/gem/YYYY-MM-DD/`) or
  given with `--downloaded`, never from the clock.
- **Functions other modules can import**: `load_units()` (the rows as dictionaries, numbers as numbers), `meta()`, and `country_table(units, kind,
  status)` (the sums by country with the units that give no figure and the places outside the atlas's list).

## 12. Companies layer

The company lists (`pipeline/companies/*.json`, published by `pipeline/companies/build_companies.py`) name the main
producers, processors and traders of each commodity and the main shipping companies by segment (owners and operators of
dry bulk ships, tankers and gas carriers, charterers, shipbrokers, liquid bulk terminals). They are a
hand-curated selection, not a ranking: a company absent from a list says nothing about its size. The rules, the
vocabulary and the review routine are in [`pipeline/companies/README.md`](pipeline/companies/README.md).

- **Figures.** A company carries at most one figure per commodity, from its own report or filing (or a page that
  states it), with the year it refers to and the page. The atlas computes nothing: the only arithmetic is a change
  of unit, written in the figure's note with the stated number and the factor. Gas volumes in cubic feet are
  converted at 0.0283168 cubic metres per cubic foot and, for a daily rate, 365 days a year; a yearly volume in
  barrels is divided by 365 days to give barrels a day; uranium in pounds of U3O8 at 0.45359 kg per pound and
  0.848 kg of uranium per kg of U3O8; coal, steel and fertiliser in short tons, where the report says that its tons
  are short tons (or net tons of 2,000 pounds), at 0.90718474 tonne per short ton; iron ore in long tons, where the
  report says that its tons are long tons (2,240 pounds), at 1.0160469 tonne per long ton. A converted figure keeps no
  more significant figures than the filing states (17 million long tons in a table of whole millions is 17 Mt, not
  17.27). A volume that covers several commodities (crude oil and products together, a
  segment's grain merchandising) is not a figure: it is written in the line of text with what it covers.
- **Order.** Within a group, rows whose figures count the same thing in the same unit (liquids production in kb/d,
  LNG sold in Mt, a fleet in ships) form a block ordered by value; each other kind of figure forms its own block;
  rows without a figure follow in the order of the file. Bases differ inside a block (attributable, 100%, a
  company's share), and each row says which; fleets are blocked by their basis too (owned, chartered-in, leased,
  managed, with ships on order). A fleet figure counts all the ships of the company that its row names, so on a class page it is the
  company's whole fleet and not its ships of that class; the row's note gives the split where the filing does (Scorpio Tankers: 93 ships,
  14 of them Handymax), and the fleet is ranked with the others of its basis whatever the mix of its ships. The basis
  is read from the words of the row's `what` ("owned", "leased", "chartered", "managed", and "on order" or its like):
  a fleet that a company reports as owned together with ships sold and leased back ("owned or sale and leaseback") is
  ranked with the owned fleets, and the row's own words say what it holds. Rows are ordered by value within a block
  whatever their year: a count of March 2026 stands among counts of the end of 2025, and each row shows its year.
- **Ownership and sanctions.** Ownership is the page's statement: state-owned, state-controlled and listed,
  listed, private or cooperative. A parent's share is the share a page states (the entry's Wikipedia article, or
  the page linked for it), with its date when the page dates it. The year stands beside every owner, of an asset or
  of a company: the year for which the page states it, or "read 2026" when the page gives none. An asset's page
  also says since when, when a page does, and links the page that names the owners when it is not the page of its
  figures. What could not be confirmed is marked "To check" there. A sanction mark names the authority and the month
  of the designation in the notice or list read ("OFAC designation of October 2020", which may not be the first)
  and links the authority's own notice or list (US Treasury OFAC, the UK sanctions list on GOV.UK); a lifted
  sanction is removed.
- **Years.** The year shown with a fact is the year of the fact. The month a page was read is shown apart ("read in
  November 2026") and is never the year of a fact.
- **Company and assets.** A company's row lists the assets of the infrastructure layer whose operator field names
  it, as operator or as an owner with a share (the name, a name in brackets, or the name without "Energy",
  "Group"…). A former owner does not count: a name preceded in the same clause by "sold by", "ex-", "formerly",
  "previously" or "bought (from)" ("Aster…; sold by Shell in April 2025" is not a Shell asset), nor a name that
  begins another listed company's ("Gazprom" in "Gazprom Neft"). The operator field is not otherwise split.
- **One owner for one mine.** Where the text of a company's entry names a mine, a smelter, a refinery or a field of the
  site lists, the operator field of that site must name the company or its parent, and a share the entry gives must be
  one of the site's shares; an entry that calls the site a former one must not find itself among its owners. The data
  check compares the two lists at each change and refuses a difference (`web/scripts/validate-owners.mjs`).
- **Class pages.** A vessel class page lists the owners, operators and charterers whose page names the class, then those
  of its segment whose page names none (a charterer stands with the kinds of ship it takes), the shipbrokers of every
  segment and, for tankers and gas carriers, the terminal operators. A row without a figure ends with its page and its year.
- **Country pages and search.** A country page lists the companies headquartered there, the shipping companies with
  their segment. The search finds a company by its name, by the short name in brackets and, a shipping company, by the
  first letters of its name ("MOL" for Mitsui O.S.K. Lines). It opens the commodity page of its first commodity, or the
  vessel class page of its first class, with the companies unfolded on its row. Where the page read names no class, it
  opens the first class of the company's segment, for a shipbroker the first class of tankers (that page lists the
  brokers of every segment); a charterer with neither opens the page of the country of its head office.

## 13. Reports, releases, review and coverage

- **Reports.** The "Report an error" button in the header of each page, and the link of the same name in the About
  window, open the new-issue form of the repository (`.github/ISSUE_TEMPLATE/report-an-error.yml`). The browser fills
  it in with the address of the page, what is selected on it (its kind and id, as the address writes them), the
  page's heading and the release and build running; nothing is sent to GitHub before the click and the site stores
  nothing. A GitHub account is needed to submit, which is GitHub's rule, and a report is a public issue. The form
  puts no label on the issue: the address never carries one, because GitHub refuses the address of a visitor who may
  not label, and the label `data-update` is used only by the update jobs for their own issues. The atlas states no
  time of answer; the owner of the repository closes the reports. The address is capped at 2,000 characters, an
  Atlas assumption (GitHub gives no figure): past it, the page address keeps only the keys that define the page
  (family, commodity, colouring, year, selection, company, route finder) and is cut if that is still too long.

- **Coverage.** `data/coverage.json` lists, for every commodity page, which of twelve blocks it has: production, reserves,
  consumption, trade, sea lanes, routes, price, assets, companies, and, for the pages of the families that have them,
  the monthly series (energy), the crop balance (softs) and the weekly export inspections (softs, present on the pages
  that have a file of them). A block a family cannot have is not a cell of its pages and
  is not counted. A block is present when the files hold at least one row, lane, route, series, asset or company for
  the page: present means there is something, not that it is complete. The routes block counts the corridors that the
  atlas generates from customs pairs as well as the benchmark routes and those written by hand, and says so. The
  file is read from the files of `data/` only (never from the raw downloads), carries the number of the release it was
  built at and no time of day, and is rebuilt by the annual update after the pages. A cell that is not present is one
  of three states. **Not applicable**: the nature of the commodity rules the block out (a crop is grown again every year,
  so it has no reserves); the reason is typed by hand, once, with the sentence of the repository it rests on, and a test
  finds that sentence in its file. **Not available for free**: a publisher's own page, read in a stated month, says
  the series is not offered free, and the alternatives looked at are named with why each fails; a cell without both is
  not given this state. **Missing**: everything else, including a block that "no free file loaded by the atlas yet"
  gives, which is the atlas's gap and not a refusal of a publisher; the missing cells are the work list, largest
  seaborne tonnage first. A reason never hides a block: when the data hold a block that carries a typed reason, the data
  win, the cell is present and the build warns that the reason is stale. A page does not lose a block it has had: the
  blocks present at the last accepted state are listed in a floor file, a rebuild that takes one from a page is refused
  by the update guard, and the source whose new files took it keeps its previous version (a stale reason or a failed
  coverage step stops nothing), and a real loss is accepted by hand (docs/UPDATING.md). The floor is raised by a
  command and lowered by a hand edit; no job changes either hand-typed table.

## 14. The map: first view, names and scale

- **First view.** The map opens on the box from -125 to 150 degrees of longitude and from -45 to 65 degrees of
  latitude (`WORLD_BOUNDS` in `web/src/map/camera.ts`; the Americas to Japan), fitted clear of the panels. The zoom
  floor is the library's pole constraint on a desktop (the world is never shorter than the screen) and a lower one on
  a narrow screen, so that the whole box fits: on a phone the world is smaller than the screen is tall, and the box is
  358 px wide on a 390 px screen. The lower floor applies to every screen narrower than 1.07 times the larger of its
  height and 724 px (up to 964 px wide at 900 px high, up to 2,057 px wide at 1,920 px high), a window of the desktop
  layout as much as a phone: a monitor turned upright (1,080 by 1,920) or a window 800 px wide and 900 px high opens
  on the whole box with empty bands above and below, where it used to open on part of it. That is a choice made
  without the owner, listed in PROGRESS.md: the whole box in view is the rule of the first view on every narrow
  screen. A phone held sideways stays cut: the band the panels leave is too short for the box. The camera is not kept
  in the address and nothing about it is stored. The "Reset view" button under the zoom buttons returns to this view,
  clear of the open page where the lowest zoom allows it (a passage page too), and leaves the page open; closing a page returns to it as well.
  Where the lowest zoom is higher than the zoom that would fit the box in the free area, the box stays wider than that area and lies under
  the page and the Controls column: measured with a lane page open, at 1,200 by 900 pixels (56 px under the page, 100 px under the Controls)
  and at 1,280 by 1,024 (65 and 105 px); it is clear of both, by 24 to 26 px, at 1,366 by 768, 1,440 by 900, 1,280 by 720 and 1,920 by 1,080.
  On a tablet (761 to 1,024 px wide and at least 501 px tall) whose free width cannot hold the box, the first view is centred on 12.5 degrees east
  and 10 degrees north (`TABLET_FIRST_CENTRE` in `web/src/map/controller.ts`), an Atlas convention tried by hand, a choice made without the owner
  and listed in PROGRESS.md; the first view of such a tablet can sit up to about 20 px from the view that "Reset view" and the closing of a page
  give (10 to 19 px at 768 and 820 px wide over repeated loads), because the legend is still taking its height when the first view is set. While
  the camera is where the atlas put it (the first view, or a "Reset view"), a resize (a phone turned on its side and
  back, a window made narrower and wider) fits the view again for the new size, so a phone turned and turned back
  opens on the first view again. Once the visitor or a page has moved the map (a drag, a wheel, a pinch, the zoom
  buttons, the flight to a page), a resize leaves it where it is and leaves the open page open; only the zoom floor
  follows the new size, so a phone turned on its side is lifted to the floor of that shape, and stays there when it is
  turned back.
- **What is drawn, and when.** Every layer is drawn at the start: the largest seaborne lanes of each group, the freight routes, the
  passages and the assets (the owner's choice, confirmed on 29 December 2026). On the Freight tab the lanes are not drawn. These rules are in
  `web/src/lib/layerRules.ts`; the switches of "Map layers" override them, one layer at a time. With a commodity chosen, the routes drawn are
  those whose cargoes name it or whose customs group is one of its groups (`web/src/lib/routeCargo.ts`); customs data do not tell thermal from
  metallurgical coal, so both draw every coal route. "Show all routes", a switch that is there once a commodity is chosen, draws every route
  again. A selected lane fades every other lane, route and overland flow to a tenth of its strength, and a selected route fades the other
  routes.
- **Icon size below zoom 0.5.** An icon is smaller below the zoom a desktop can reach (0.72 of its size at zoom 0.5,
  0.5 at zoom -0.5, in between linearly), so that the icons overlap less on a phone's first view. Every asset
  is still drawn at every zoom. The values are an Atlas convention, chosen by looking at 390 and 360 px wide screens.
- **Passage markers.** A marker answers a pointer or a finger on 24 px, and on up to 32 px on a touch screen where its neighbours leave room
  (`web/src/map/markerRules.ts`); its ring is drawn 10 px wide, 6 for a minor passage at the world view. Where two areas overlap (Malacca
  and Singapore are 10 px apart at the world view), the passage whose centre is nearest answers.
- **What moves.** The particles run along the lines all the time, except under the reduced-motion setting (below). What moves once besides them
  (the lanes when they first appear and when a commodity is chosen, the ship of a selected lane, the passages under alert) is in section 18,
  "What moves on the map and in the price window".
- **The Pacific.** A line that crosses the antimeridian continues past 180 degrees so that it is drawn in one piece;
  the map draws the world again on each side, so a line is seen whole when the screen shows the world twice. On a
  screen that shows about one turn of the world (a 1440 by 900 screen shows 358 degrees at its first view, which the
  test of the copies prints; other screens show other widths) such a line is two stubs, one at each edge, and nothing
  joins them. Particles are drawn on every copy of a line that is in view.
- **Reduced motion.** Under the system's reduced-motion setting the camera moves without animation and the
  particles stand still: the overlay is drawn when something changes (a move, a resize, a new set of lines, the
  setting itself) and not on every frame. The Route finder's scroll to its result is not the camera and does not
  follow the setting. There is no opening, and the mark that stands for a page on its way does not move (section 18,
  "The opening and the waiting sign").
- **Country names.** The names are those of the country index (`data/countries/index.json`), the same as on the pages:
  Natural Earth's `NAME`, except where the atlas writes the name itself in `NAME_FIX` of `pipeline/geo/build_countries.mjs`
  (36 entries; some of them repeat Natural Earth's own spelling). The abbreviations that are not in that list are
  Natural Earth's, such as "Central African Rep." and "Antigua and Barb.". The place of a name is Natural Earth's `LABEL_X`, `LABEL_Y`, kept as the `at` of
  the index, not a computed centre. The names come in four size classes by the area of the country's box in square
  degrees, above 300, above 40, above 6 and below (`COUNTRY_TIERS` in `web/src/map/labelRules.ts`): 21, 65, 62 and 91
  of the 239 rows of the index. The thresholds are an Atlas convention, chosen to show the largest countries at the
  world view; they are not an area of land. The largest class is drawn at every zoom (the first view of a phone is
  below zoom 0, which a layer's zoom limit cannot express); the others from zoom 2.0, 3.2 and 4.4, also an Atlas
  convention: Natural Earth's `min_label` is for its own tile pyramid and is not used. A name is never moved to avoid a flow. On the opening
  view, and until a commodity or a country is chosen or the map is at zoom 4.2, where the names of the assets begin, the names of the countries
  and the seas are over the lanes, the routes and the icons, so that they can be read (`placeNames`); after that, the lanes, the routes, the
  overland flows and the icons are over the names, and a name is covered by those that cross it. A
  name that would overlap a name already placed is not drawn at that zoom (the rule of the map library: the larger box
  first inside a class, the larger class first), so that at the world view of a phone most names are left out. While a
  colouring is on, the countries that carry a share label have no name, since the label sits on the same point, and the
  names that stay sit on the colouring: they are drawn in navy at 1 with a white halo 2 px wide instead of the slate with a cream halo of 1.2 px (`LABEL_ON_FILL`), chosen by looking at three colourings (crude oil, wheat exports, copper) at the first view and
  at zoom 3.5 on Europe. No contrast of a glyph against a coloured fill is claimed: what a test computes is the text against its halo, the halo
  against the strongest tint of each family colour, and the text against the plain land. Two share labels never overlap: the larger share
  is drawn and the other is left out until the map is closer (`labelsThatFit` in `web/src/map/markerRules.ts`). The cut of a name by the edge of the screen or by a panel is dealt with
  for the first rank only: see "Names at the edge" below.
- **Sea names.** The names and places of the oceans, seas, bays and gulfs are those of Natural Earth's marine areas
  1:50m (Physical Labels), in the version `data/geo/seas.json` states (5.1.0), built by `pipeline/geo/build_seas.mjs`.
  The file holds the polygons of scale rank 0 to 3 of the classes ocean, sea, bay and gulf: 68 names, of which 7 oceans
  (rank 0), 22 of rank 1, 28 of rank 2 and 11 of rank 3. Straits and channels are left out, because the atlas draws its
  passages as markers (`data/freight/chokepoints.json`) and a passage should not be named twice: of the 74 polygons of
  rank 0 to 3, 6 are dropped for that reason (Luzon Strait, Davis Strait, Hudson Strait, Mozambique Channel, Drake
  Passage and English Channel); the polygons of rank 4 and above are not used. The place of a name is the polygon's point
  of inaccessibility (the point of the polygon farthest from its edge), rounded to 0.1 degree, not a hand-placed label;
  the Scotia Sea is a sliver, whose point rounded to 0.1 degree falls outside it, so the builder keeps the fewest decimals at
  which every point is inside its polygon (two for that one) and stops if none is.
  The names are Natural Earth's English names as published (`name_en`; for the oceans `name`, because the two Atlantic
  polygons share one `name_en` and so do the two Pacific ones; two of the seven, the Indian and the Southern, are written
  in capitals in the file and are set in title case by the builder), and they are the words the site's own pages use: when it was written,
  `web/src` and `data` held "Persian Gulf" throughout, "Sea of Japan" and "South China Sea" in the passages file,
  "Arabian Gulf" once (the note of one oil field) and "East Sea" nowhere. The atlas takes no position on any naming
  dispute: it shows the names Natural Earth publishes. The names are drawn in capitals, spaced, and in a blue that is
  not the colour of a country name; the oceans have no zoom limit, the other ranks appear from zoom 1.8, 3.0 and 4.2
  (`SEA_MINZOOM` in `web/src/map/labelRules.ts`), an Atlas convention like the country thresholds. Sea names sit under
  the country names and under the names of the ports and assets in the order of placement: when a sea name and another name would overlap, the other
  name is drawn and the sea name is not. Natural Earth's README says of these polygons: "The
  boundaries of physical regions should be taken with a grain of salt."
- **Names of ports and assets.** The ports, terminals, mines, refineries, smelters, fields and stores are named from zoom
  4.2 (`ASSET_LABEL_MINZOOM` in `web/src/map/labelRules.ts`), to the right of their icon, in the name the atlas's own
  files give them without the list of places in brackets that ends some of them ("Hydro aluminium smelters (Årdal,
  Husnes, ...)" reads "Hydro aluminium smelters"; a bracket in the middle of a name stays). Pipelines are not named: a
  line has no single point, and its name is on its page and in its tooltip. The icons are those of the layer: every
  asset is drawn at every zoom, icons may overlap, and a name is drawn under the icons, so that an icon always covers a
  name it overlaps. A name never moves to avoid a flow or an icon, and a name that would overlap a name already placed is
  not drawn at that zoom while the icon always is. A country name wins a collision with the name of an asset: from
  that zoom, and at every zoom once a commodity or a country is chosen, the layers are stacked, from the bottom, as the sea names, the pipeline lines, the asset names, the country names, the overland flows, the icons
  and the opened asset, then every lane and route (`NAME_STACK` in `web/src/map/labelRules.ts`; no test reads a browser's style: the tests run the installers' steps on a made-up style, in every order in which the names, the overland flows and the icons can be installed, and check the result against the stack; and since the layers of the lanes are added at load when no lane is drawn, as on the Freight tab, before the icons are, the lanes and routes are put back on top of the style when the icons are added, `raiseSeaLines`), so that a country name
  is under every icon and every flow (the overland flows of a commodity page too, which lie over the names) and over a pipeline line of the infrastructure layer. The atlas has no one measure of size across the asset types
  (capacities are in different units), so the name that wins a collision is chosen by type, in this order: port, LNG
  export terminal, LNG import terminal, refinery, smelter, mine, field, store (`ASSET_ORDER`), and inside a type by the
  order of the data files. That order and the zoom of 4.2 are Atlas conventions, choices made without the owner and listed in PROGRESS.md. A
  dimmed asset (one that opens after the year selected in History) keeps its dimming in its name, and the opened asset
  keeps its name at every zoom.
- **Names at the edge.** A name of the first rank, an ocean or a country of the largest class, is not drawn cut by an edge of
  the map or by a panel drawn over it. When the camera comes to rest, when the canvas is resized and when a panel changes
  (a page opens or closes, the Controls or the Legend fold or unfold, the sheet takes another snap, the price drawer or the
  History bar opens or closes: one frame after the change, and again when the panel has finished sliding), never during a move,
  the box of each such name is estimated from its place, its size, its wrapping and its letter spacing on each copy of the world in
  view (`namesAtEdge` in `web/src/map/labelRules.ts`; the estimate takes every letter wider than the lettering has it, which a test
  checks against the glyph file). A name whose box crosses an edge of the canvas, or the border of one of the rectangles of the
  top bar, the Controls panel (or its folded button), the Legend (or its button), the open page (the column or the sheet), the
  price drawer and the History bar (`OVERLAYS` in the same file; each is the element's `getBoundingClientRect()` in the map's
  coordinates, taken only while the element is displayed) is left out by its layer's filter until the camera or the panel comes to
  rest where it fits. A name wholly in view, wholly out of it, or wholly under a panel (where it is not seen) is untouched. A
  name is tested on every copy of the world in view and its layer draws every copy, so a name cut on one copy leaves the others
  too. This is an Atlas rule, chosen because the map library draws a name that is only partly on the screen: without it the first
  view of a phone showed "OUTH ACIFIC CEAN" and a window 1,024 by 768 pixels wide showed "TH PACIFIC OCEAN" beside the
  Controls panel. What it does not cover: the names of a smaller rank may be cut by the edge of the screen and by the panels, as
  on any map that is panned, a name can be seen cut for the time of a move, since the rule runs when the camera stops, and the
  zoom and Reset view buttons are not looked at: on a phone a name of the largest class can cross them by a few pixels (a
  box 8 px wide crossed the group of the two buttons by 2 px at 320 by 568, in most states of the screen: the first view, the Legend open or closed,
  a page closed, the History bar open or closed, and not with a page or the price drawer open; at 390 by 844 it happened once, with a page open, a box of 80 by 32 px,
  which may hold smaller names, overlapping the group over 28 by 22 px; it did not happen at 768, 1,024, 1,280 and 1,440
  px wide). The buttons are left out of `OVERLAYS` on purpose: adding them would take a
  country name off the first view of a phone, which has not been looked at.
- **Scale bar.** From zoom 4 the map shows a scale bar in nautical miles under its buttons (the map library's own
  control, 100 px wide at most; the unit of the distances on the freight pages). A nautical mile is 1,852 metres. The
  length is worked out on a sphere of the library's mean radius, 6,371,008.8 m (`earthRadius` in the installed
  `maplibre-gl`), between two points 100 px apart on the horizontal line through the middle of the canvas, and the bar
  is cut to a round figure (1, 2, 3 or 5 times a power of ten). It is right on that line only: under Mercator one pixel
  stands for a different length at each latitude, in proportion to the cosine of the latitude. On a canvas 900 px high
  centred on 45 degrees the length per pixel at the top and bottom edges differs from that on the middle line by about
  24% at zoom 4 (the view spans 29 to 57 degrees of latitude) and by about 6% at zoom 6. At the world view no single
  length is right, so none is drawn: the bar appears from zoom 4 (`SCALE_MIN_ZOOM` in `web/src/map/camera.ts`), an Atlas
  convention. On a phone the middle of the canvas is behind the sheet, a few degrees of latitude from the middle of
  the part of the map that stays in view, and the bar still reads the middle of the canvas.
- **What the first view says.** The About window's first tab opens on what the atlas is: the sentence of `web/src/lib/intro.ts`
  (one source, which is also the sentence the page shows with scripts off), then a line of counts of commodities, freight routes,
  vessel classes, chokepoints and infrastructure assets, then a sentence on where the freight is in the interface. The counts are
  read from the atlas's own files and are the same counts as Search's "Browse by kind", as of the release
  (`scopeLine` in `web/src/lib/scope.ts`; discontinued routes are counted as Search counts them, an asset is counted once per type
  and identifier, and a list that has not arrived leaves its noun out of the line, and the line itself when none has). The line
  never counts lanes or prices and carries no year: the years and sources of the data are in the Data freshness tab. Nothing on
  the opening screen tells the visitor what to do, so the answer to "where is the freight" is in the About window, which the
  visitor opens. The order of the tab (what the atlas is before the news) and the fourth bullet under "What it does not do" (no
  freight rates are printed; the voyage calculator works on figures the visitor types) are a choice made without the owner, listed
  in PROGRESS.md.
- **Title, description, storage.** The page's title and description say "freight", carry no number and make no claim about the terms of
  the data; the tab's title is "<page> · Commodity Flows Atlas" (the brand is the page's `og:site_name`, a constant of
  `web/src/lib/title.ts` when a page has none), and the long title of the home view is never used as a page's name (the report link
  and the citation name the brand there). The title, the description and the label of the phone's sheet ("Commodities, freight,
  route finder, map layers") are a choice made without the owner, listed in PROGRESS.md. Nothing is stored in the browser: the owner
  decided that nothing about the Controls and the Legend is kept between visits, and the atlas holds to that for everything else (a
  choice made without the owner, listed in PROGRESS.md). `web/scripts/no-storage.test.mjs` fails on a storage, a cookie, a cache, a service
  worker or `window.name` in any file of `web/src`, and its list of exceptions is empty. After a new deploy an open tab may ask for a script chunk that no longer exists; it
  then reloads once, by asking the page's own navigation entry whether the page is itself the result of a reload
  (`web/src/lib/reloadGuard.ts`). A page that is gets no automatic reload, so a chunk that stays missing cannot loop; the part
  it asked for is not shown, and the atlas says so in its place ("This part of the atlas could not be loaded: its file did not arrive, or the site's files have
  changed since this page was opened.", `web/src/lib/loadFailure.ts`): in the panel for a page, and where the map's notices show for
  the About window. A page of the same kind stays so until the visitor reloads; a page of another kind loads.
- **The Guide.** A tab of the About window, second in the row, opened by the visitor and never on load. It describes the screen, the
  controls, the legend, the units, the map, the pages, Prices and History, the phone and tablet layouts and the keys, in the interface's
  own words: the legend's words (`web/src/lib/legendText.ts`) and the labels of the controls, the layers, the colour options and the
  vessel segments come from the code that draws them, and the Guide prints them from the same constants. A test makes a control, a
  legend entry, a unit or a key handler without an entry fail the build (`web/scripts/guide.test.mjs`, `web/scripts/guide-keys.test.mjs`,
  `web/scripts/legend-text.test.mjs`): a new file that handles keys, a new dropdown, a new top-bar button, a new button, chip group, column or cell of
  the two "Latest months" blocks, a new legend word or a new unit in the commodity menu fails until the Guide has an entry for it. Every sentence is indicative and was tried in the browser when
  it was written; where the interface does something that was not meant (the map can be tilted and rotated by the keys and tilted by
  two fingers, and Reset view leaves a tilt), the Guide says what
  happens and not what was meant. The Guide stores nothing and adds nothing to the address. It describes the interface of its release
  and does not follow a later change by itself: a test shows that a control has an entry, not that the entry is still true, so a
  package that changes a control, a legend entry or a key updates its entry, and `web/scripts/guide-run.cjs`, run by hand against a dev
  server before a release (`docs/UPDATING.md`, "Releasing"), prints what each behaviour is so that a person can read it against the
  Guide. The tab itself and the absence of a "?" key (the About button opens the window, and the Guide is its second tab) are a choice
  made without the owner, listed in PROGRESS.md.

## 15. The map: boundaries and territories

**Convention.** The country shapes are Natural Earth's `ne_50m_admin_0_countries`, version 5.1.1 (the registry entry
`naturalearth` states the version), in Natural Earth's default view. Natural Earth says of it: "Natural Earth shows de
facto boundaries by default according to who controls the territory, versus de jure."
(<https://www.naturalearthdata.com/downloads/50m-cultural-vectors/>, read 25 November 2026) and, on the page of the
Admin-0 countries file: "Natural Earth Vector draws boundaries of countries according to defacto status. We show who
actually controls the situation on the ground. Please feel free to mashup our disputed areas theme to match your
particular political outlook."
(<https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/>, read 25 November 2026).
Natural Earth does not apply one rule to every disputed or self-administered territory: a point inside some of them
falls in a shape of their own, a point inside others falls in the shape of a country (for most of them the country that claims
them or the country that administers them), and a point inside some falls in no shape (read on the shapes the site serves, `data/geo/countries.topo.json`, at places of Natural
Earth's populated-places file, at points that the atlas computed inside the polygons of Natural Earth's disputed-areas
layer, and at two points that the atlas chose by hand). The atlas has not chosen a view of its own and does not judge Natural Earth's. *Atlas assumption A1*: the atlas
treats Natural Earth's default view, in the version named, as its convention, so the map shows the situation of that
version of the file, not of the day a visitor looks.

**What the map draws, area by area.** The table lists every area of Natural Earth's layer of breakaway and disputed areas at
1:10m (version 5.1.1), which the atlas does not read or draw, in the order of the names of the layer (letters without accents,
capitals and small letters alike), then of its ids. For each area it says where the country shapes of the map put the points
tested for it. The points are of three kinds, kept with the version and checksum of the file each comes from in
`pipeline/tests/fixtures/border_probes.json`: places of Natural Earth's populated-places file; for each area, a point inside
its polygon that the atlas computed from the layer (inside one part, for an area of several parts); and two points that the
atlas chose by hand, "Point chosen inland of Dakhla" and "Point chosen in the Golan Heights". A point that lies in no shape of
the map is followed by "(in no shape)", and an area whose points all lie in no shape has "(in no shape)" for its shape. The
notes are Natural Earth's words, as its file spells them, not the atlas's.

| Area of Natural Earth (its id) | Its note | Points tested that it holds | Shape of the map that holds them | Shape has a customs code in CEPII BACI |
|---|---|---|---|---|
| Abkhazia (B35) | "Self admin.; Claimed by Georgia" | Interior point, Abkhazia polygon; Sukhumi | Georgia (GEO) | yes |
| Abu Musa I. (B73) | "Admin. by Iran; Claimed by UAE" | Interior point, Abu Musa I. (in no shape) | (in no shape) | - |
| Abyei (B13) | "Admin. by Sudan; Claimed by South Sudan" | Interior point, Abyei | Sudan (SDN) | yes |
| Aksai Chin (B07) | "Admin. by China; Claimed by India" | Interior point, Aksai Chin | China (CHN) | yes |
| Artsakh (B38) | "Self admin.; Claimed by Azer." | Interior point, Artsakh polygon; Stepanakert | Azerbaijan (AZE) | yes |
| Arunachal Pradesh (B00) | "Admin. by India; Claimed by China" | Interior point, Arunachal Pradesh | India (IND) | yes |
| Azad Kashmir (B09) | "Admin. by Pakistan; Claimed by India" | Interior point, Azad Kashmir | Pakistan (PAK) | yes |
| Bajo Nuevo Bank (Petrel Is.) (B41) | "Claimed by Colombia, Jamaica, Nicaragua and the United States" | Interior point, Bajo Nuevo Bank (Petrel Is.) (in no shape) | (in no shape) | - |
| Bara Hotii Valleys (B02) | "Admin. by India; Claimed by China" | Interior point, Bara Hotii Valleys | India (IND) | yes |
| Bassas da India (B27) | "Admin. by France; Claimed by Madagascar" | Interior point, Bassas da India (in no shape) | (in no shape) | - |
| Baykonur (B40) | "Leased to Russia by Kazakhstan" | Interior point, Baykonur | Kazakhstan (KAZ) | yes |
| Belize (B51) | no note | Interior point, Belize | Belize (BLZ) | yes |
| Bhutan (Chumbi salient) (B76) | "Admin. by Bhutan; Claimed by China" | Interior point, Bhutan (Chumbi salient) | Bhutan (BTN) | yes |
| Bhutan (northwest valleys) (B75) | "Admin. by Bhutan; Claimed by China" | Interior point, Bhutan (northwest valleys) | Bhutan (BTN) | yes |
| Bir Tawil (B94) | "Between Egypt and Sudan" | Interior point, Bir Tawil | Sudan (SDN) | yes |
| Bird Island (B48) | "Admin. by Venezuela; Claimed by multiple" | Interior point, Bird Island (in no shape) | (in no shape) | - |
| Br. Indian Ocean Ter. (B69) | "Admin. by U.K.; Claimed by Mauritius and Seychelles" | Interior point, Br. Indian Ocean Ter. (in no shape) | (in no shape) | - |
| Brazilian Island (B85) | "Claimed by Brazil and Uruguay" | Interior point, Brazilian Island | Argentina (ARG) | yes |
| Ceuta (B60) | no note | Interior point, Ceuta (in no shape) | (in no shape) | - |
| Corner of Artigas (B92) | "Admin. by Brazil; Claimed by Uruguay" | Interior point, Corner of Artigas | Brazil (BRA) | yes |
| Courantyne Headwaters (B15) | "Admin. by Guyana; Claimed by Suriname" | Interior point, Courantyne Headwaters | Guyana (GUY) | yes |
| Crimea (B89) | "Admin. by Russia; Claimed by Ukraine" | Interior point, Crimea; Sevastopol; Simferopol; Kerch | Russia (RUS) | yes |
| Cyprus U.N. Buffer Zone (B43) | no note | Interior point, Cyprus UN buffer zone; Nicosia | Cyprus (CYP), N. Cyprus (CYN) | yes, no |
| Demchok (B03) | "Admin. by India; Claimed by China" | Interior point, Demchok | China (CHN) | yes |
| Diego Garcia NSF (B44) | "Leased to U.S.A by U.K.; Claimed by Mauritius and Seychelles" | Interior point, Diego Garcia NSF (in no shape) | (in no shape) | - |
| Dokdo (B39) | "Admin. by South Korea; Claimed by Japan" | Interior point, Dokdo (in no shape) | (in no shape) | - |
| Donetsk People's Republic (C02) | "Self admin.; Claimed by Ukraine" | Interior point, Donetsk People's Republic polygon; Donetsk | Ukraine (UKR) | yes |
| Doumera Island (B87) | "Admin. By Eritrea; Claimed by Djibouti" | Interior point, Doumera Island (in no shape) | (in no shape) | - |
| Dragonja River (B82) | no note | Interior point, Dragonja River | Croatia (HRV) | yes |
| East Jerusalem (B98) | "Admin. By Israel; Claimed by Palestine" | Interior point, East Jerusalem | Palestine (PSE) | yes |
| Europa Island (B26) | "Admin. by France; Claimed by Madagascar" | Interior point, Europa Island (in no shape) | (in no shape) | - |
| Falkland Is. (B12) | "Admin. by U.K.; Claimed by Argentina" | Interior point, Falkland Is. polygon; Stanley | Falkland Islands (FLK) | yes |
| Gaza (B53) | no note | Interior point, Gaza; Gaza City | Palestine (PSE) | yes |
| Gibraltar (B55) | "Admin. By U.K.; Claimed by Spain" | Interior point, Gibraltar (in no shape) | (in no shape) | - |
| Gilgit-Baltistan (B08) | "Admin. by Pakistan; Claimed by India" | Interior point, Gilgit-Baltistan polygon; Gilgit | Pakistan (PAK) | yes |
| Glorioso Is. (B24) | "Admin. by France; Claimed by Madagascar" | Interior point, Glorioso Is. (in no shape) | (in no shape) | - |
| Golan Heights (B16) | "Admin. By Israel; Claimed by Syria" | Interior point, inside the Golan Heights polygon (area of Majdal Shams); Point chosen in the Golan Heights | Israel (ISR) | yes |
| Guantanamo Bay USNB (B50) | "Leased to U.S.A. by Cuba; Claimed by Cuba" | Interior point, Guantanamo Bay USNB | Cuba (CUB) | yes |
| Halayib Triangle (B93) | "Admin. by Egypt; Claimed by Sudan" | Interior point, Halayib Triangle (Hala'ib) | Egypt (EGY) | yes |
| Hans Island (B21) | "Admin. by Denmark; Claimed by Canada" | Interior point, Hans Island (in no shape) | (in no shape) | - |
| Ilemi Triange (B74) | no note | Interior point, Ilemi Triange | Kenya (KEN) | yes |
| Ilemi Triangle (B17) | "Admin. by Kenya; Claimed by South Sudan" | Interior point, Ilemi Triangle | Kenya (KEN) | yes |
| Isla del Perejil (B62) | "Admin. by Spain; Claimed by Morocco" | Interior point, Isla del Perejil | Morocco (MAR) | yes |
| Islas Chafarinas (B65) | "Admin. by Spain; Claimed by Morocco" | Interior point, Islas Chafarinas (in no shape) | (in no shape) | - |
| Israel (B91) | no note | Interior point, Israel; Jerusalem (NE point) | Israel (ISR), Palestine (PSE) | yes, yes |
| Jammu and Kashmir (B05) | "Admin. by India; Claimed by Pakistan" | Interior point, Jammu and Kashmir polygon; Srinagar; Leh | India (IND) | yes |
| Juan De Nova I. (B23) | "Admin. by France; Claimed by Madagascar" | Interior point, Juan De Nova I. (in no shape) | (in no shape) | - |
| Junagadh and Manavadar (C01) | "Admin. by India; Claimed by Pakistan" | Interior point, Junagadh and Manavadar | India (IND) | yes |
| Korean Demilitarized Zone (north) (B11) | "Since 1953 a 2 km buffer north of the military demarcation line, patrolled by North Korea" | Interior point, Korean Demilitarized Zone (north) | North Korea (PRK) | yes |
| Korean Demilitarized Zone (south) (B10) | "Since 1953 a 2 km buffer south of the military demarcation line, patrolled by South Korea" | Interior point, Korean Demilitarized Zone (south) | South Korea (KOR) | yes |
| Korean islands under UN jurisdiction (B84) | "Since 1953 islands south of maritime Northern Limit Line, patrolled by South Korea including Yeonpyeong, Baengnyeong, and Daecheong Is." | Interior point, Korean islands under UN jurisdiction (in no shape) | (in no shape) | - |
| Kosovo (B57) | no note | Interior point, Kosovo polygon; Pristina | Kosovo (KOS) | no |
| Kuril Is. (B29) | "Admin. by Russia; Claimed by Japan" | Interior point, Kuril Is. | Russia (RUS) | yes |
| Lawa Headwaters (B14) | "Admin. by France; Claimed by Suriname" | Interior point, Lawa Headwaters | France (FRA) | yes |
| Luhansk People's Republic (C03) | "Self admin.; Claimed by Ukraine" | Interior point, Luhansk People's Republic polygon; Luhansk | Ukraine (UKR) | yes |
| Matthew and Hunter Is. (B66) | "Admin. by New Caledonia for France; Claimed by Vanuatu" | Interior point, Matthew and Hunter Is. (in no shape) | (in no shape) | - |
| Mayotte (B22) | "Admin. by France; Claimed by Comoros" | Interior point, Mayotte | France (FRA) | yes |
| Mbane Island (B52) | "Admin by Gabon; Claimed by Equatorial Guinea" | Interior point, Mbane Island (in no shape) | (in no shape) | - |
| Melilla (B61) | no note | Interior point, Melilla | Morocco (MAR) | yes |
| Mount Scopus (B99) | "Admin. By Israel; Claimed by Palestine" | Interior point, Mount Scopus | Palestine (PSE) | yes |
| N. Cyprus (B20) | "Self admin.; Claimed by Cyprus" | Interior point, N. Cyprus polygon; Kyrenia; Famagusta | N. Cyprus (CYN) | no |
| Navassa I. (B34) | "Admin. by U.S.A.; Claimed by Haiti" | Interior point, Navassa I. (in no shape) | (in no shape) | - |
| Near Om Parvat (B88) | "Admin. by India; Claimed by Nepal" | Interior point, Near Om Parvat | India (IND) | yes |
| No Man's Land (Fort Latrun) (B78) | "Admin. By Israel; Claimed by Palestine" | Interior point, No Man's Land (Fort Latrun) | Israel (ISR) | yes |
| No Man's Land (Jerusalem) (B79) | "Admin. By Israel; Claimed by Palestine" | Interior point, No Man's Land (Jerusalem) | Palestine (PSE) | yes |
| North Borneo (C04) | no note | Interior point, North Borneo | Malaysia (MYS) | yes |
| Olivenza (B67) | "Admin. by Spain; Claimed by Portugal" | Interior point, Olivenza | Spain (ESP) | yes |
| Paracel Is. (B47) | "Admin. by China; Claimed by Vietnam and Taiwan" | Interior point, Paracel Is. (in no shape) | (in no shape) | - |
| Penon de Alhucemas (B64) | "Admin. by Spain; Claimed by Morocco" | Interior point, Penon de Alhucemas | Morocco (MAR) | yes |
| Peñón de Vélez de la Gomera (B63) | "Admin. by Spain; Claimed by Morocco" | Interior point, Peñón de Vélez de la Gomera (in no shape) | (in no shape) | - |
| Pinnacle Is. (B18) | "Admin. by Japan; Claimed by China and Taiwan" | Interior point, Pinnacle Is. (in no shape) | (in no shape) | - |
| Rockall I. (B31) | "Admin by U.K.; Claimed by Ireland, Denmark, and Iceland" | Interior point, Rockall I. (in no shape) | (in no shape) | - |
| S. Georgia (B32) | "Admin. by U.K.; Claimed by Argentina" | Interior point, S. Georgia | S. Geo. and the Is. (SGS) | no |
| S. Sandwich Is. (B33) | "Admin. by U.K.; Claimed by Argentina" | Interior point, S. Sandwich Is. (in no shape) | (in no shape) | - |
| Samdu Valleys (B04) | "Admin. by India; Claimed by China" | Interior point, Samdu Valleys | India (IND) | yes |
| Sapodilla Cayes (B80) | "Admin. by Belize; Claimed by Honduras and Guatemala" | Interior point, Sapodilla Cayes (in no shape) | (in no shape) | - |
| Šarengrad Island (B95) | no note | Interior point, Šarengrad Island | Croatia (HRV) | yes |
| Scarborough Reef (B70) | no note | Interior point, Scarborough Reef (in no shape) | (in no shape) | - |
| Serranilla Bank (B42) | "Claimed by Colombia, Honduras, Nicaragua, and the United States" | Interior point, Serranilla Bank (in no shape) | (in no shape) | - |
| Shaksam Valley (B06) | "Admin. by China; Ceded to China by Pakistan; Claimed by India" | Interior point, Shaksam Valley | China (CHN) | yes |
| Shebaa Farms (B58) | "Admin. By Israel; Claimed by Lebanon" | Interior point, Shebaa Farms | Israel (ISR) | yes |
| Siachen Glacier (B45) | "Claimed by Pakistan and India" | Interior point, Siachen Glacier | Siachen Glacier (KAS) | no |
| Somaliland (B30) | "Self admin.; Claimed by Somalia" | Interior point, Somaliland polygon; Hargeisa; Berbera | Somaliland (SOL) | no |
| South Ossetia (B37) | "Self admin.; Claimed by Georgia" | Interior point, South Ossetia polygon; Tskhinvali | Georgia (GEO) | yes |
| Southern Patagonian Ice Field (B97) | "Claimed by Chile and Argentina; under survey" | Interior point, Southern Patagonian Ice Field | Argentina (ARG) | yes |
| Spratly Is. (B46) | "Claimed by China, Taiwan, Malaysia, the Philippines, and Brunei" | Interior point, Spratly Is. (in no shape) | (in no shape) | - |
| Swains Island (B71) | "Admin. by American Samoa for U.S.A.; Claimed by Tokelau" | Interior point, Swains Island (in no shape) | (in no shape) | - |
| Taiwan (B77) | "Self admin.; Claimed by China" | Interior point, Taiwan polygon; Taipei | Taiwan (TWN) | S19, read as Taiwan |
| Tiran and Sanafir Is. (B68) | "Admin. by Egypt; Claimed by Saudi Arabia" | Interior point, Tiran and Sanafir Is. (in no shape) | (in no shape) | - |
| Tirpani Valleys (B01) | "Admin. by India; Claimed by China" | Interior point, Tirpani Valleys | India (IND) | yes |
| Transnistria (B36) | "Self admin.; Claimed by Moldova" | Interior point, Transnistria polygon; Tiraspol | Moldova (MDA) | yes |
| Tromelin I. (B25) | "Admin. by France; Claimed by Mauritius and the Seychelles" | Interior point, Tromelin I. (in no shape) | (in no shape) | - |
| UNDOF Zone (B49) | "UN Patrolled Zone in Syria" | Interior point, UNDOF Zone | Syria (SYR) | yes |
| Vukovar Island (B96) | no note | Interior point, Vukovar Island | Croatia (HRV) | yes |
| W. Sahara (B19) | "Admin. by Morocco; Claimed by Western Sahara" | Interior point, W. Sahara claim polygon held by Morocco; Laayoune; Ad Dakhla (in no shape); Smara; Point chosen inland of Dakhla | Morocco (MAR) | yes |
| W. Sahara (B28) | "Self admin.; Claimed by Morocco" | Interior point, W. Sahara polygon held by the Sahrawi side; Bir Lehlou | Western Sahara (ESH) | no |
| Wake Atoll (B59) | "Admin. by U.S.A.; Claimed by Marshall Islands" | Interior point, Wake Atoll (in no shape) | (in no shape) | - |
| West Bank (B54) | no note | Interior point, West Bank; Ramallah | Palestine (PSE) | yes |
| West of Essequibo River (B56) | "Admin. by Guyana; Claimed by Venezuela" | Interior point, West of Essequibo River | Guyana (GUY) | yes |

In the last column, "yes" says that the shape has a code in CEPII BACI, not where a reporter files the trade of a territory
drawn inside it, which the atlas does not know (Atlas assumption A2, below).

In Natural Earth's own file of populated places a point can carry the code of one country and fall in the shape of another: its
"Nicosia" (adm0 CYP) falls in the shape of N. Cyprus (CYN), and its "Jerusalem" (adm0 ISR) falls in the shape of Palestine (PSE).
Natural Earth's point "Ad Dakhla" (adm0 MAR) lies in no shape of the map, and every other point listed for W. Sahara (B19),
"Point chosen inland of Dakhla" among them, falls in the shape of Morocco (MAR).

The shapes of the map are Natural Earth's 1:50m shapes, simplified by the atlas for the site (`-simplify` with `keep-shapes`, in
`pipeline/geo/build_countries.mjs`), so a point near an edge can lie in another shape of the map than in Natural Earth's own
1:50m file of countries. The points for which the two differ are these: "Ad Dakhla" (adm0 MAR): the shape of Morocco (MAR)
in Natural Earth's file, no shape in the map; "Famagusta" (adm0 CYN): no shape in Natural Earth's file, the shape of N.
Cyprus (CYN) in the map; the interior point of Ceuta (B60): the shape of Morocco (MAR) in Natural Earth's file, no shape in
the map; the interior point of Diego Garcia NSF (B44): the shape of Br. Indian Ocean Ter. (IOT) in Natural Earth's file, no
shape in the map; the interior point of No Man's Land (Fort Latrun) (B78): the shape of Palestine (PSE) in Natural Earth's
file, the shape of Israel (ISR) in the map; the interior point of S. Sandwich Is. (B33): the shape of S. Geo. and the Is.
(SGS) in Natural Earth's file, no shape in the map.

**Trade follows the customs code.** CEPII BACI has no code of its own for some territories the map draws (the page of
each of those that has a page of its own says so; "Other Asia, nes" is read as Taiwan, section 1 of this file). *Atlas
assumption A2*: the atlas does not know whether a reporter's figures include a territory that the map draws apart or one
that it draws inside another country, and moves no trade figure with the map.

**Names.** The names are Natural Earth's short English names with the adjustments of `NAME_FIX` in
`pipeline/geo/build_countries.mjs`. *Atlas assumption A3*: a name is not a statement of status.

**The notice.** The About window and the README carry the same text:

Country shapes are Natural Earth's default view (version 5.1.1). Natural Earth does not apply one rule to every disputed
or self-administered territory: it draws some as shapes of their own and keeps others inside the shape of a country,
for most of them the country that claims them or the country that administers them; some lie in no shape of the map. The boundaries, names and designations
on the map do not imply official endorsement or acceptance, and the atlas takes no position on the status of any
territory.

**What the map does not do.** It follows no other convention and names no organisation as the authority for a boundary.
It has no point-of-view switch (nothing is persisted, and every view would need its own scheme of ids). It does not
outline claimed or self-administered areas and draws no claim line. It draws no maritime claim and no territory that
Natural Earth's countries file does not draw. It is not refreshed by a workflow and no job watches for a new version of
the file (the registry says "not refreshed by a workflow"): a new version is read by hand.

## 16. Colours and the cues that do not rest on colour

The atlas checks its colours against a simulation of colour vision and against the surfaces of the map, and where two
colours stay close it names what tells them apart besides the colour. No data method of this file depends on it.
`web/scripts/colour-screens.test.mjs` does the checking; every figure below is computed there or read from the palette
module, and the same test reads this section and fails if a number written here is not the one it holds. The style is one light style,
Nautical: a pale sea, a cream land, navy ink; no dark style and no switch exist.

- **The simulation.** Protanopia, deuteranopia and tritanopia are simulated at severity 1.0 in linear sRGB, with the
  matrices of Machado, Oliveira & Fernandes (2009), as the validator of the `dataviz` skill gives them ("CVD transforms at
  severity 1.0 (linear RGB)", read on 26 November 2026) and as `web/scripts/cvd.mjs` copies them. *Atlas assumption*: this
  is a model of colour vision, not a measure of any person's. Partial colour vision (anomalous trichromacy) is milder
  than the dichromacies simulated here, so a pair that passes is not clear to everyone and a pair that fails is not lost to
  everyone.
- **The distance and the thresholds.** The distance of two colours is 100 times their Euclidean distance in OKLab, after
  the simulation when there is one. Two colours of one screen must be at least 15 apart for unsimulated vision and at least 8
  apart under each of the three simulations; a pair between 6 and 8 is accepted only with a second cue; a data colour must
  reach a contrast ratio of 3.0:1 (WCAG 2.x relative luminance) against the ocean and against the land of the map. Flow lines and pipelines are drawn opaque at rest, so
  the floors are measured on the colour as typed. A colour that is also set as text on a panel has a darker "ink" variant that
  reaches 4.5:1 on the panel and on white (`web/scripts/style-rules.test.mjs`); the page ground of the static pages is the land
  colour for the same reason. Below 8
  every pair is accepted only with a second cue, and the test marks those under 6 when it prints them. These numbers are the
  constants of that validator, taken as the atlas's own rule. They are not a standard.
- **The screens.** A screen is a set of colours drawn at the same time. On the map: the lanes by family, the routes by
  vessel class, the pipelines and the Freight family's cyan, which no line takes, compared with one another as lines; the five status
  rings, the chokepoint and the alert colour, as points; and each status ring against the family colour of the icon it
  circles. Then the four ship-type series of the port and passage charts, the three series the price drawer charts at most,
  and the seven event kinds of the History bar and the event pages. A line and a point differ in shape before they differ in
  colour, so lines are not compared with points. The lists are in the test and take their colours from the module.
- **Pairs that stay close.** The test lists each pair that falls under the thresholds with a cue from a closed list and a
  reason. `dash`: a pattern. `glyph`: a shape, the ring and badge of a status. `label`: a word beside the colour, in the
  legend or in the hover (for the four pairs of a lane and a pipeline the word is in the hover of the pipeline only, because
  the legend does not key the colours of the pipelines). `place`: the marks are not drawn where each other is: the
  products pipeline lies on land and a Tankers route at sea, except at the pipeline's Houston end, where 12 hand-written routes (8 of them Tankers
  routes) come within 11 km of the line and none does anywhere else along it, and except where a generated corridor, which the yearly build
  draws (their number depends on that build), comes within 11 km of the line: it does so only
  within 30 km of one of its own two ends and never runs along it (read from `data/freight/routes.geo.json`
  and the line of the pipeline; there the hover of the pipeline names it and the hover of a route gives its name and its vessel
  class, so the two are told apart by the word and not by the place); the freight cyan colours no
  line, and the accent, which is the colour of the interface and no line colour, rings the opened asset; and the alert colour is drawn on no map mark. A `dash` or `glyph` cue is backed by a test of
  `web/scripts/palette.test.mjs`, which the colour test checks is still there; a `label` or `place` cue is a statement, and its
  entry names the files where it is true, which the test reads. A pair in the list that is already far enough apart fails
  the test, so the list cannot keep a pair that no longer needs it. The Energy lane and the Tankers route are one ochre, the
  Metals lane and the Dry bulk route one blue, and Dry bulk and Container are one colour to a deuteranope: `dash`. The
  Idle ring on the icon of an energy asset, and the Damaged ring against the chokepoint marker: `glyph`. Gas carriers, the
  freight cyan, Softs and the gas pipeline: `dash` for a route against a lane and for a route against a gas pipeline, `place`
  for the freight cyan, `label` otherwise. Nine of the 31 pipelines of `data/infrastructure/pipelines.geojson` lie at sea for
  a quarter or more of their line, read against the country shapes the map draws, and all nine carry gas; Dry bulk and Gas
  carriers routes run along some of them, so the place does not tell a route from a gas pipeline: a route is dashed, a
  pipeline that is operating is solid and one that is not operating has a pattern of its own. Conflict and Accident, Canal and Infrastructure, Weather and
  Policy, and the other event pairs that fall short: `label`, since the kind of an event is a word on its page, in the
  lists of events and in the price drawer; the tick of the History bar gives the date and the title, not the kind.
- **One module.** The colours of the families, the vessel classes, the statuses, the pipelines, the events and the charts,
  the inks, the colours on navy, the brand mark, the surfaces of the map, the dash patterns and the rule below, are written once, in `web/src/lib/palette.ts`. The legend's
  status keys and the map's status icons draw the rings with one function of that module, and the tests read it.
  `styles/tokens.css` holds the same hues, inks and surfaces as custom properties, and `web/scripts/palette.test.mjs` compares them.
- **Text colours.** The inks `--ink-0` to `--ink-2`, the accent and the seven inks of the hues (the four families, the
  chokepoint, the alert and the positive change) are checked as text on the panel (`#fdfbf5`), on white and on the land
  colour, which is the ground of the static pages; each reaches 4.5:1 on all three (minimum 4.80, `--positive-ink` on the
  land). The palest ink, `--ink-3`, is set on the panel and on white only (5.05:1 on the panel) and never on the sea or on a
  pale land tint. `web/scripts/style-rules.test.mjs` computes these from `tokens.css`. The floors were re-based when the light
  style came: they were written for a dark ground, and `CONTRAST_FLOOR` in `colour-screens.test.mjs` was measured again on the
  new ground.
- **Dash patterns.** The patterns of the map's lines are lengths in multiples of the line width: long dashes for Dry bulk, dash
  and dot for Tankers, dots for Gas carriers, short dashes far apart for Container. The selected route is solid. A solid line
  has a white edge, so that two crossing colours stay apart on the sea and on the land; the selected line (a lane, a route or
  a pipeline) has a navy edge instead, since every line at rest is opaque and the width alone would not tell it. Alternative
  routings, mixed lanes and overland arcs have a pattern of their own, and so do pipelines that are not operating. *Atlas
  convention*: two patterns are told apart when the numbers of their elements differ, or their shares of the drawn length
  differ by at least 0.15, or the longer period is at least 1.5 times the shorter; the module holds the two numbers, and the
  test of the patterns applies the rule to the four routes and to every other pattern the map draws, after checking that each
  has a gap: an even number of elements, each above 0, with at most 0.85 of the length drawn, so that a solid line written as a
  pattern, such as `[6, 0]`, is not taken for one. The Container series of the port and passage charts is dashed with 6 px
  drawn and 4 px empty, and the sample before its name in the readout has the same pattern, 12 px wide (a dash, a gap and the
  start of the next dash; a wider sample makes the readout of the passage chart wrap at 1440 px); the pattern was chosen by looking.
  The dashed edge is cut at each weekly corner, so on a very jagged series it can read as dots.

What is not done, and why:

- **No alternative or high-contrast palette.** It would be a setting to remember, and nothing is stored in the browser.
- **No new hue for Container or Policy.** Dry bulk and Container, and Weather and Policy, are one colour to a deuteranope; the
  dash and the word carry the difference. The hues of the light style were moved in lightness to reach the contrast, not changed in kind.
- **The outline is dark on a pale land, and no other was tried.** The land is 1.24:1 on the ocean; the country outline is 4.56:1 on the ocean and 5.66:1 on the land;
  the colour `coast` of the palette, which no layer draws, would be 7.25:1 on the ocean. They are measured and left as they are.
  Only the data lines carry data: every data colour reaches the minimum, and the lowest, the Freight family colour, is 3.1:1 on
  the ocean and 3.8:1 on the land.
- **The dash of a route is read where the lines are isolated:** in the legend, on the route and vessel-class pages, and on the thin
  routes. On the corridor from Hormuz to Bab el-Mandeb at zoom 3.6 the trunk through the Red Sea and the Gulf of Aden stays a
  solid band under the casing, the particles and several routes laid exactly on each other, and longer elements did not help. So on that
  corridor the Energy lane and the Tankers route, and the Metals lane and the Dry bulk route, are told apart only where a line
  stands alone.
- **The Container class is drawn on fewer routes than any of the three classes the legend names** (the test compares them in
  `data/freight/routes.json`; the routes of the class are generated corridors, which the yearly build can add or drop, so no
  number is kept) and is not named in the legend, which lists Dry bulk, Tankers and Gas carriers.

These are choices made without the owner, listed in PROGRESS.md.

## 17. What assistive technology gets

A person who cannot see the canvas and the charts, or who uses only a keyboard, gets what the browser exposes of them: roles,
names, descriptions and the place where the focus goes. This section says what the atlas adds for that person, what it does
not, what was measured and what was not. The added texts are visually hidden, except one sentence in the About window's "Known
limits"; nothing is stored in the browser, and no data file, source or scheduled job is involved.
`web/scripts/a11y-source.test.mjs` reads this section and fails if a name, a role or a figure written here is no longer the one
the code holds; `web/scripts/chart-text.test.mjs` tests the paragraph and the table against every lane, route, passage and port
file; `web/scripts/announce.test.mjs` tests the status sentences on made inputs and on the vessel-class file.

- **What is described.** The summary of a chart is one paragraph that `web/src/lib/chartText.ts` computes in the browser from the
  points the chart draws, over the window it shows (the range button in force), in the chart's own number and date formats,
  which are those of its readout. It gives the number of values, the first and the last date, the latest value, the lowest and
  the highest, and how many of the values are Atlas estimates. It adds no figure the chart does not draw, and it does not repeat
  the source and the years: the chart sits in a section whose source line follows it. *Atlas convention*: of equal values the
  earliest is named; on a stack the summary speaks of the total, the sum of the series, which is left out at a point where no
  series has a value, and gives the last value of each part; "Latest" is the last point with a value, not the last point;
  a value that the atlas estimated is counted and said ("Atlas estimate"), and a point flagged as an estimate that has no value is
  not counted; on a weekly chart a date is written "week of <date>", because a weekly point is dated by the first day of its
  week. The unit is the chart's own (vessels/day, Mt/day): "weekly average" is not added to it. There is no summary for the price
  chart, whose series have different units and up to thousands of points: its name carries the first and last month of the
  window instead, and its statistics block, its date lookup and, where the terms of its source allow one, its CSV file are its
  equivalent. There is none for a chart with several series that are not stacked, with one exception: the chart of the two
  declarations of a lane in "Latest months" has the words of the summary once for each declaration, led by the declarer's label
  ("Declared by Germany: ..."), in the order of the series, each over that declaration's own months, `summaryEach` of
  `web/src/lib/chartText.ts`. A declaration is never added to the other or set against it. The chart of a single declaration is
  a one-series chart and has the ordinary paragraph.
- **The paragraph is exposed, the description of the map is hidden, and why.** The image of a chart (`role="img"`) is the plot
  alone, with a short name; the range buttons, the date lookup and the readout are ordinary content outside it, so that nothing
  that can be operated lies inside an image. The summary follows the image in the reading order, exposed, with no
  `aria-hidden` and no `aria-describedby`, so that a reader that goes through the page in browse mode reads it once, in its
  place. The map is the other way round. *Atlas assumption*: the canvas is a focusable element inside `role="application"`, where
  a screen reader passes the keys to the page and browse mode does not apply, so its description is read once, when the canvas
  takes the focus, through `aria-describedby`, and the paragraph that holds it is `aria-hidden` so that it is not read again as
  text. Both choices follow the definitions of the roles; neither was heard with a screen reader.
- **The table.** The annual volume chart of every lane page and route page carries a visually hidden `table` after its summary:
  a caption (the chart's name), a header row, one row for every year, a "Year" column and a "Volume, Mt" column in the chart's
  own number format, and a "Note" column only when some year has a note. The notes are the strings of the chart's own hover list
  (a year estimated from the declared value or from a volume in the United States' export statistics, a year checked against
  another source, a year with no figure, a year not shown because the declared value does not fit the tonnage) and "Atlas
  estimate" for any other estimated year that has a figure. The monthly chart of the "Latest months" block of a lane page carries the same hidden table: the first column is the month, there is one column for each declaration, so that a lane two countries declare has one for each reporter and none adds them, and a "Note" column
  names, for a month in which a reporter's own window has no figure, "none recorded" (the words "no figure" for a reporter whose figures are an estimate), and calls a month of an estimate that has a figure "Atlas estimate"; with two declarations, each note is led by the reporter's name. A month outside the window of a reporter has no note. The table has no control, no download and no copy. The weekly
  charts of the passages and the ports and the price chart have no table: their equivalents are their CSV files, the calendar-year
  lines and the sums of the last 52 weeks, the statistics and the date lookup. *Atlas assumption*: a table of more than
  `MAX_TABLE_ROWS` rows, 160, is not an equivalent anyone navigates, and the guard refuses it; the test reads every lane file and
  the history of every route and fails if the longest passes it. A visible "Table" control is not built: it would be new visible
  content on every lane and route page, and the choice is not made.
- **The price chart.** The image of the price chart is named by `priceChartName` of `web/src/lib/chartText.ts`: the series, each with its unit and currency
  as shown, then, when they are on, that the lines are indexed to 100 at the start of the period in view, that the prices are real, that the scale is
  logarithmic and that each series has its 12-month average, then the period in view. When a series file cannot be loaded the explorer says "The price
  series could not be loaded." in a status region that is in the page, empty, before any file fails (the rule of the weekly port traffic message), and
  prints no file name. Its own choices (a series, a unit, a currency, a switch) are not announced by the status line; the readout is a polite region.
- **The "Latest months" block of a lane page.** Its chart is read by its summary, once for the declaration of one reporter and
  once for each of the two when two countries declare the lane; its figures (the last twelve months, the base year as declared,
  the change) are text with their labels; the name of a reporter that is a country is a button that opens the page of that
  country.
- **The folded table "Latest months, as declared" of a commodity page.** The title is a button that carries `aria-expanded` and
  shows or hides the table; the chips of the reporters are a `role="group"` named "Reporter", each a button with `aria-pressed`;
  the table is a `role="table"` named by the group and the reporter, with a header row and a row of cells for each partner; the
  line of 24 months and its column header are `aria-hidden`; the change of a row is read with its hidden words, a count of months with the word "months", a window
  with no month with its count of none, and a mark with its sentence; the button that
  shows all rows or fewer follows the table, outside it, and carries `aria-expanded`; the name of a partner that is a country is
  a button that opens that country's page, which takes the place of the page that was open, and the browser's Back button
  returns to it with the fold closed.
- **The map.** What is exposed: the chokepoint markers, each a button (`role="button"`) named for the passage and described by the
  figure of its hover card (the note, the counter's label, the value with its unit, its source and its year), which is left out
  while the registry has not yet given the source's name, so that the raw source id is never read; the labelled countries of the
  colouring (the share labels, each a button whose name holds the value, the share, the source and the year); the zoom and reset
  buttons; the two skip links ("Skip to controls", "Skip map markers"), which are not altered; and the canvas, named "Map view"
  inside the region named "World map of commodity flows" inside the main region "Map", with a description that says what the map
  draws now (the commodity or the family, the country isolated, the colouring with its year and source, the year of the
  History bar when it has moved, and which layers are drawn, with the number of seaborne lanes, of overland or pipeline flows
  (when there are any) and of routes when the map has counted them for this very view). The description is recomputed with every signal it reads, the year included; it is not a live
  region. What is not exposed: the lanes, the routes, the icons and the fills of the canvas, which are not objects. Their
  equivalents are the lists of the pages: the Search, the commodity page, the country pages, "All passages", the vessel-class
  pages and the route pages; the About window's "Known limits" says so. **The hover cards are for the pointer and announce
  nothing, by design.** `role="application"` is kept: removing it could take the keyboard's panning and zooming from the people
  it serves, and whether it is what makes the arrow keys reach the canvas needs a person who uses a screen reader to say.
- **What is announced.** One polite status line (`role="status"`, `aria-live="polite"`, `aria-atomic="true"`), mounted once, whose
  sentences are written by `web/src/lib/announce.ts`: "Routes by vessel class: <class>. N routes shown." when a vessel class is
  chosen; "Freight view: V vessel classes, N routes shown." when the classes are cleared on the Freight view or the Freight tab
  is picked; "<country> isolated: N seaborne lanes and M routes shown." when a country is isolated (with overland or pipeline flows
  drawn, "N seaborne lanes, K overland or pipeline flows and M routes") (with no commodity chosen the lanes are the
  largest of each commodity group, so the sentence says "the largest lanes of each commodity group" and counts only the routes),
  and "All countries shown." when it is released; "<commodity>: countries coloured by <measure>, <year>, <source>." or
  "Country colours off." when the colouring changes on the same commodity (the colouring that the atlas itself gives a commodity of
  a link, when the catalogue arrives, is not a change); "<commodity>: N seaborne lanes shown." when a commodity is chosen or
  cleared, "N seaborne lanes and K overland or pipeline flows" when it has overland or pipeline flows, which are the Legend's
  words "Seaborne lanes" and "Overland / pipeline", and "no seaborne lanes and no overland or pipeline flows" when it has none; "<family>: K commodities." for a family; and "Opened: <title>." for a page that a click or a link opened
  while the focus stays outside its panel. *Atlas convention*: a count is spoken only if it carries the stamp of its own change
  (the map writes, for each set of lines it draws, the number of distinct lines drawn and the number of the change that was
  pending), so a sentence never carries a count that predates its change; a sentence carries its counts only when every count it
  needs is known (a commodity with overland or pipeline flows needs the count of the seaborne lanes and that of those flows, a
  country the lanes, the flows and the routes: zero is a count, not known yet is not), so that it never says "0 seaborne lanes" of
  a commodity whose overland flows are drawn and not counted yet; after `SETTLE_CAP_MS`, 2 seconds, the sentence is spoken
  without any of its counts, the name of the choice alone ("Natural gas."); a page that a key opened is not announced, because its heading takes the focus; "Opened" waits
  `OPENED_AFTER_MS`, 700 milliseconds, to see whether the focus has reached the page, and a page whose heading is still its
  own identifier (the views print it while they load) has no title yet: the sentence has nothing to say without it, so it waits
  for the title up to `OPENED_CAP_MS`, 10 seconds (the title comes when the page's chunk and file have loaded, which on a slow link
  or a slow processor is later than 2 seconds), and says nothing rather than the identifier if the title has not come by then; the
  visitor's next act replaces the wait. A change
  is spoken only when it follows an act of the visitor, within `ACT_WINDOW_MS`, 1.5 seconds: a pointer press, a click that no press
  or key came before (how assistive technology activates a control), a move in the history (Back, Forward or an edited address: the store
  notes it just before it applies the address, so that the line knows of the act when it judges the change that the move causes; the first
  address, applied at load, is not a move and notes nothing), or one of the keys Enter, Space, the four arrows and Escape (the other keys, Tab among them, are not choices), so
  that a key pressed while the page loads does not make the atlas's own choices the visitor's; a year change alone is silent, because the History caption says it;
  hovers and what stands for a page or a block on its way are not announced; the Search, the Route finder, the History caption, the price readout, the
  copy feedback and the map notice keep their own regions and are not repeated. The same sentence twice is written twice: the node
  is emptied and the text set in the next frame.
- **Focus.** A dropdown of the Controls hands the focus to its own button when a choice closes it under the focus, or when its "x"
  disappears, so that the focus does not fall to the page; the colour choice is a group of toggle buttons (`role="group"`, each button
  with `aria-pressed`), not a radio group. Prices and History take the focus, as a region with a ring drawn inside its box, when they
  are opened with Enter or Space, and not when they are clicked (the ring is that of `:focus-visible`: none after a click). One clock tells a key from a click: Enter or Space within the last 20 seconds
  (`keyboardActivated` of `web/src/lib/pageFocus.ts`, which holds the only listener, shared with the heading of a page). The bound is the
  one of the Search's wish for the page of a result, which a price series chosen with Enter makes too (the price explorer, closed or already open, then takes the focus if nothing holds it or the Search still does, as a page does), because a view can arrive long after the key (its code loads on the first opening,
  and a slow processor is busy first). The key stands for the view only while nothing has ended it: a press of the pointer, a move in the
  history, an edited address, and a focus that has moved elsewhere since the key each end it, so that a view that a click, a link or a
  restored address opens never takes the focus, and neither does one that arrives after the visitor has gone elsewhere. Escape hands the
  focus back to the control that opened the page, the price explorer or the timeline: the element that held the focus when the panel
  opened, unless nothing held it, the body did, or it was part of the map and not a chokepoint marker (`useFocusReturn` of `web/src/App.tsx`,
  with the rule in `web/src/lib/focusOpeners.ts`). A panel opened from such a place has no opener: it does not inherit the one that an
  earlier page left, and a panel that has closed keeps none. **A row that leaves with its page.** A button that stays
  (the share label of a country on the map, a chokepoint marker, an event of the timeline) still holds the focus when the page that it
  opened arrives, and hands it to the heading. A row of the page that the new one replaces (a row of "Top exporters" of a commodity page,
  the name of a reporter or of a partner in a "Latest months" block) leaves the document with that page, and the focus is then on the
  body. That is not a focus that has moved elsewhere: `keyboardActivated` still counts the key when the element that held the focus has
  left the document and nothing else has taken the focus, and the heading takes it. The store ends the key itself (`endKey`) before it
  applies the address of a move in the history, or an edited one, because a browser can call the store's listener before the clock's own:
  the page of that address would otherwise pass for the one that the key opened. `web/src/lib/pageFocus.ts` holds the one rule that every
  page follows. One Escape closes one layer: a Controls dropdown that holds the focus, then the series picker
  or the Options or notes window of the price explorer (one at a time), the price board, the explorer, the page and the History timeline; the picker and these windows leave the
  press to a Controls dropdown, the Search or the About window when the focus is in one of them (`holdsOwnEscape` of `web/src/lib/focusOpeners.ts`). The explorer takes its own press when it closes
  (it hears the key before the page's handler when it was open at load), so that an address with a page and an explorer closes one of them for each press; the Options and notes windows close with the
  explorer and when the Price board opens, and a row of the board chosen with Enter closes the board and gives the focus to the explorer, by the rule of a price chosen in the Search.
- **Hidden text.** The texts that only assistive technology reads are: the summary of a chart, the table of an annual chart, the
  description of the map and of the chokepoint markers, the status line, and the words "against the <year> average" before a
  percentage of the monthly tables of the energy pages, "against <month year>" before the change of a petroleum stock (the
  end of the year before), and "against <year> as declared" (for an estimate, "against <year>, same source") before the change of a row of the table of "Latest months, as
  declared" of a commodity page; the other hidden words of the pages (a unit after a value, the Search's and the
  Route finder's counts) were there before. The small line charts that sit in a row (the weekly transits of each passage in "All passages", and the trend line of a row in
  the ranked tables and the monthly tables) are decoration for assistive technology (`aria-hidden`): the row beside each is text
  and carries the latest figure and what it is set against (the passage's transits and tonnes against the average of 2023; the
  value and share of a country; the latest month and its change), but not the shape of the line. None of them contains an
  instruction or names a key: they say what is, never what to do. The test that guards this reads the first word of each new sentence against a closed list of imperatives; it is coarse and
  is not a proof.
- **What is not claimed.** No conformance to WCAG or to any other standard is claimed. The checks are structural: the tree of
  roles and names that one browser, Chromium, exposes; the source tests of `web/scripts/a11y-source.test.mjs` and the unit tests of
  the two modules, which run in the checks on GitHub; and one scripted browser run by hand per release, `web/scripts/a11y-run.cjs`,
  which prints what the browser exposes and asserts nothing. **No screen reader was used, and Firefox and Safari were not run**:
  every statement above is about what the browser exposes, not about what a person hears. The rows of the port table are laid out
  with `display: contents`, a known weak point in Safari, which was not measured. The roles used are `img`, `status`, `group`,
  `application`, `table` and `button`, as WAI-ARIA 1.2 defines them (the W3C Recommendation, https://www.w3.org/TR/wai-aria-1.2/, read on
  1 December 2026); none of its sentences is quoted here.
- **What is left on purpose.** Tables for the weekly and price charts (a few hundred to thousands of rows, past the guard; their
  CSV file is the full table); a chart with a keyboard cursor; the ticks of the History bar, which stay in the tab order beside
  its Previous and Next event buttons; names on the sections of the pages (naming each would make a landmark of each); a CSV of the
  annual history of lanes and routes (the table is on the page); an announcement of the hover cards, of a page on its way (its sign says
  "Loading the page" in words that can be read) and of a year change; a text for the shape of the small line charts of the rows; the keys of the map and any instruction; a person's test with a screen reader, and runs in Firefox and Safari.

These are choices made without the owner, listed in PROGRESS.md.

## 18. The first load and the pages a search engine can read

What the page asks for when it opens, and in which order. The document that is served before the script runs and the pages made at
build time for search engines are described below it as they are built. No figure of the atlas depends on this section.

### The first view

The page's own script (`web/src/main.tsx`) asks for the catalogues first (the sources, the commodities, the countries, the freight
catalogue). Then, in the same script, `prefetchFirstView()` (`web/src/lib/firstView.ts`) asks for the files that the first view is about
to need, instead of leaving them to the map: the map's layers start only after the map's `load` event and the country shapes, which on
a slow connection is about three seconds after the script could have asked. It asks through the page's own loader (`load()` in
`web/src/lib/data.ts`), which keeps the answer, so the layer that asks for the same file later gets the same promise: a file is asked for
once. It changes when a file is asked for, never which layer is drawn, and it keeps nothing in the browser.

What it asks for depends on the state the address starts the page in (the store has applied the address when the script runs; the
plan is `web/src/lib/firstViewPlan.ts`):

| Starting state | Asked for when the script runs, in this order | Asked for later |
|---|---|---|
| The default view: no address, or an address whose keys leave the view at its default (only a colouring of the countries, for instance) | the country shapes, the sea names, the route lines, the lanes of the overview (one file the build writes, see "The overview lanes"), then each asset file, all requested at once | nothing else at the start |
| Any other state: a commodity, a family tab, a selection of any kind, a year, a vessel filter, a Route finder question, the price drawer | nothing | everything, by the layers, when the state needs it, as before |

For a state other than the default the plan asks for nothing at all: `OTHER_STARTS_ASK` in `firstViewPlan.ts` is false. The constant is
set from a measure, not by a rule: with the country shapes, the sea names and the route lines asked for at the start of a page opened
from a link, the files that page asks for itself once its catalogue is in (the route's events file, for a route) arrived later than
without them, by more than the 0.3 s that was allowed, so those files are left to the layers, as before. The files of the first view
are asked for all at once and not the shapes first: asked alone, the shapes arrived about as early as they do now but the lanes gained
almost nothing.

Three rules decide the order:

- **The files that the owner's decisions make necessary are all kept.** Every layer is on at the start and every asset is drawn at
  every zoom (section 14, "What is drawn, and when"), so no file waits for a click: only the moment it is asked for changes.
- **A file is asked for as soon as the page's own script runs, through the page's own loader.** A `<link rel="preload">` in the document
  was measured and was worse (the files then compete with the page's own script for the connection, and the panels came later); a font
  preload moved the first text later. Neither is used.
- **A page opened from a link is not delayed by files it does not draw yet.** Whatever the address describes beyond the default view is
  a view that draws other files first; the lane and asset files of the default view are not asked for there.

What the first view still asks for, and what the load does not change, is listed under "What the load leaves" at the end of this section.

On the audit's profile the lane files and the last asset file were received about 1.2 to 1.7 s sooner than without the prefetch, and
the country shapes 0.4 to 0.7 s later, since they share the connection with the other files; the map draws its lanes when both are in,
so the first view is complete about as much sooner as the lanes. The routes catalogue, which the page asks for after its first render,
queues behind the prefetched files and arrived about 2 s later. The panels and the map canvas were within 0.2 s of what they were.
Measured on 1 December 2026, three runs of each build, one after the other.

For one release, the twenty-second, the opening view drew the largest lanes and the passages only. Every layer is drawn again since:
the owner's choice. What it costs on the same profile, that release first and the present build second: 20 files asked for, then 29;
944 kB received, then 1,063 kB; the last lane file after 5.1 to 5.9 s, then the last asset file after 6.2 to 6.7 s; a layout shift of
0.007, then 0.015 (0.07 before the twenty-second release). The machine of the measure draws the map without a graphics card: with
nothing else to do it was kept busy for 3.5 to 5.0 s by the lighter view and for about 54 s by the view with every layer. The page's
own script takes 3.5 to 4.7 s of it whatever is drawn; the rest is the drawing, which a graphics card does elsewhere. Measured on 29
December 2026, three runs of each build, one after the other.

*Assumptions, named as such.* The times in the measure are those of the audit's slow profile (1.6 Mbit/s down, 750 kbit/s up, 150 ms of
latency, processor four times slower, cache off, the page served by a local static server of the built folder that compresses text and sends `Cache-Control: max-age=600`,
and, started as `GZ_GEOJSON=1 node web/scripts/serve-dist.cjs <folder> <port>`, compresses `.geojson` too; without that setting the server sends `.geojson` as it is
and the asset files arrive later; every figure of this section was measured with `GZ_GEOJSON=1`, as the public site was read to do, see below), three runs, on a machine shared with other work: they compare two builds run one
after the other in the same conditions and are not a promise about any other connection or any other server. That local server
speaks HTTP/1.1; the headers and the protocol of GitHub Pages were not read by this measure. The measure is a script run by hand
(`web/scripts/first-view.cjs`, with `web/scripts/serve-dist.cjs`), not by the checks: a throttled browser run is too unsteady for them. What
the checks keep is the list of files by starting state (`web/scripts/first-view.test.mjs`): a file added to the first view, or one that
no layer asks for, fails it.

These are choices made without the owner, listed in PROGRESS.md: the prefetch depends on the starting state, and the page opened from a
link is left as it was unless the measure shows that it is not delayed.

### What the page shows before the script runs

The document that the site serves is an empty `<div id="app">` until the script runs, with the cover of the opening beside it (see "The
opening and the waiting sign"), which stays hidden without scripts. For a visitor who runs no script, and for a
program that reads the document as it is served, the build writes into it, at the marker `<!--static-intro-->` of `web/index.html`
(`web/scripts/site-build.mjs`, a step of the build that reads the page's own files and writes none):

- the name of the site, which is the `og:site_name` of the page (not its `<title>`, which may say more);
- the sentences that say what the atlas is, read from `web/src/lib/intro.ts`: the About window prints the same constant, so the two
  cannot differ, and a test reads the window's source for it;
- the sentence the page already carried for a visitor without scripts (that the page needs JavaScript to draw the map), read from the
  page and not typed again;
- the line that names the author, with two addresses (`AUTHOR` in `web/src/lib/links.ts`): the About window, the Controls panel, the
  footer of every static page and the page for a missing address print the same line, and `web/scripts/author.test.mjs` compares them;
- a run of links for each list of pages that the build is given (the pages of the site that are made at build time). It holds none
  until the build is given a list.

The block holds no figure and no image, asks for no font and no file, and its colours are read from the stylesheet of the atlas's own
design tokens (`web/src/styles/tokens.css`), not typed. It is written inside a `<noscript>` element: a visitor who does not run scripts
reads it as a short page in a column, in the system fonts. One who runs them has it on the screen in one case only, when the application
does not start: the script of the opening then puts the same block in the page, after 6 seconds, or at once when the application's own
script cannot be fetched. The block leaves again if the application comes after all. The build never fails for it: if the marker, the
name or a token cannot be read, the build prints a warning and leaves the page as it was.

A second form exists and is off: the same block as an ordinary element under the app, invisible for half a second and then shown until
the app has painted its first screen, which then removes it. The paper of the opening would cover it: it would be seen under reduced
motion, or once the opening has left. It would put a sentence on the first screen of the visitors who run
scripts, so it is the owner's to accept, and it is built behind one constant (`INTRO_WHILE_LOADING` in `site-build.mjs`) and tested in both
forms. Its measure is given to the owner with the question. This is a choice made without the owner, listed in PROGRESS.md: the block is
inside `<noscript>`.

*Assumption, named as such.* Whether a search engine reads the links of a `<noscript>` block in the first document, and whether it
indexes what they lead to, is not known and is not claimed: it is its decision. The sitemap is the second route.

### The opening and the waiting sign

The mark of the atlas is a pair of dividers, the tool that measures a distance on a chart: its legs and the arc between them also draw
the A of Atlas. Its drawing and its movement, about one second long, are written once, in `web/src/lib/brandMark.ts`: the top bar, the
opening, the waiting sign and the icons (`web/scripts/make-icons.mjs`) take them from there.

- **The opening.** When the atlas opens or is loaded again, the mark draws itself on a sheet of paper, with the name of the atlas under it.
  It then flies to its place in the top bar while the paper fades: 1.6 seconds in all (`OPENING` in `web/src/lib/markRules.ts`). The build
  writes it into the document (`web/scripts/opening.mjs`), so that it starts before the application's own script has arrived. Nothing waits
  for it: the map and its files load under it. If the top bar is not there after 1.1 seconds, the mark draws itself again every 1.5 seconds
  and leaves as soon as the bar is there. A mark that leaves in the middle of its drawing opens its legs on the way, and its arc fades in:
  the script of the page makes the map in that time, and the line of the arc would come too late. After 6 seconds the mark leaves in any
  case: a page that is there is shown, and an empty one has the words described above. A page that comes back from the browser's own cache
  does not play the opening again.
- **The waiting sign.** Where a page is on its way, the same mark stands over the words "Loading the page" once the wait has lasted 150
  milliseconds. It draws itself every 1.5 seconds and leaves when the page is there (`web/src/lib/waiting.ts`). Where one block of an
  open page is on its way there are grey lines that do not move, so that a page never holds two things that move while they wait. Both
  take the same room. The blocks of a page arrive one after the other and each moves down what stands under it: the sign adds nothing to
  that.
- **What ends them.** A press, a key, the wheel or a touch ends a movement at once and reaches the page as if nothing moved; so do a tab
  that is hidden, a page that is left and, on a device that draws slowly, three frames in a row of more than 120 milliseconds. Before
  the application is there, there is no page under the opening: the mark then stands still until the page comes. The movements follow the
  clock and not the frames. They change the transform and the opacity, and the dash of the line that draws the arc, and move nothing else of
  the page. A press during the waiting sign stops the movement in course; the next one begins at its time while the page is still on its way.
- **Under reduced motion** there is no opening, and the mark of the waiting sign stands still.
- **For assistive technology** the opening is hidden and takes no focus; the title of the page and the first focus are as they would be
  without it.

On the audit's profile (see "The first view") something stands on the screen after 0.9 to 1.0 s, without the opening after 3.0 to 3.8 s.
The top bar, the first drawing call of the map, the lanes, the country shapes and the last asset file came when they came before: the
medians of the two builds are at most 0.15 s apart, and two loads of the same build up to 1.5 s. The layout shift was the same. The
mark leaves for the bar 0.1 to 0.2 s after the bar is there, and the paper is gone 0.6 to 1.0 s later. The opening adds 8.4 kB to the
document, 2.5 kB as it is sent. Measured on 29 December 2026, the two builds in turn, twelve loads of each at 1440 by 900 and nine at
412 by 915, with the map's own drawing calls switched off: they keep a machine without a graphics card busy for longer than the whole
load. The mark had another drawing at that time; the two drawings, loaded in turn, gave their first picture at the same moment.

The mark, the opening and the waiting sign are the owner's choice.

### The overview lanes

The map's first view draws the largest lanes of ten groups of goods, a few of each (`OVERVIEW` in `web/src/lib/laneOverview.ts`). The
lane file of a group holds every lane of the group, in every year, with its geometry and its history, and the first view draws a small
part of it. The build therefore writes one file, `data/freight/lanes-overview.json` in the build folder, that holds exactly what the first
view draws: for each group, the lanes it would pick from the full file, whole and unchanged, the ports those lanes name, the fields of the
group that the layer reads, and the scale the lanes are drawn at (the largest figure of the whole group in any year, in Mt, as the layer
finds it from the full file). The file is made from the lane files of the commit that is built, by `web/scripts/site-build.mjs`; it is not
tracked.

The layer uses the file only in the default view: no commodity, no country, no family tab, no vessel filter, no selected lane, and no
past year in any group. Any other state loads the full lane files, as before, and so does a visitor's page when the file is absent or is
not the overview (the dev server, a build that could not write it). The rule that picks the lanes is one function (`overviewItems`),
which the build and the layer both call.

On the audit's profile, with the first view asking for the one file, the lanes were received about 1.4 to 1.9 s sooner than when it asked
for the ten lane files, the last asset file about 0.9 to 1.4 s sooner, and the country shapes no later. The
panels and the map canvas were within the noise of the machine. A page opened from a link (a commodity, for instance) asks for the same
files as before. Measured on 1 December 2026, three runs of each build, one after the other, with the local server and the conditions
described under "The first view": the figures compare two builds and are not a promise about the public site.

*Assumption, named as such.* The lanes of the overview are the lanes the layer would pick from the full files of the same commit. A
test proves it on the real files (`web/scripts/lane-overview.test.mjs`): it restates the layer's own loop, compares the lanes and their
order, the scale and the ports for every group, and fails when a lane file changes shape.

### The order of the search

The search lists its results kind by kind. The kind whose best result matches the typed text best comes first (a name or a code typed
whole, then words of the names, then words of the rest, such as an operator or a region, then words with a wrong letter); where two match
equally well the order is fixed: commodities, countries, chokepoints, vessel classes, lanes, freight routes, companies, infrastructure,
ports of the lanes, events, price series. Inside a kind the one whose name on the site is the typed text comes first, and the results that
match equally well stand in the order of their tonnage, the largest first. One rule gives the tonnage: the largest yearly figure that the
atlas holds for the thing. The words that ask for what the pages hold ("exports", "trade", "production") need not be found: "coal exports"
gives the results of "coal".

| Result | The tonnage that orders it |
|---|---|
| Lane | its flow of the latest year |
| Commodity | the larger of the world exports of its page and of the seaborne trade of its customs groups |
| Country | its recorded trade, in and out, of every customs group, by sea and over land; for the European Union, the trade of its members with the rest of the world |
| Freight route | the latest year of its customs corridor |
| Chokepoint | the larger of 365 days of PortWatch's daily volume and of the tonnage of the pairs whose route has to cross it |
| Infrastructure | the larger of its capacity and its output (a capacity in ore treated is left out), and for a port the last 52 weeks of PortWatch |
| Port of the lanes | the flow of the lane it opens |
| Vessel class | the deadweight of its typical ship |
| Company | its figure for the commodity typed, or its largest one |
| Price series | that of its commodity; a spread or a ratio of two series has none |

Barrels and cubic metres are turned into tonnes with the conversions of section 10. These figures are of different years and definitions:
they are enough for an order and not for a statement, so the list prints none of them. The pages print the figures that they are made
from, each with its source and its year. A result with no such figure comes after those that have one. The events have none: of those
that match equally well the newest comes first.

The figures of the lanes, the commodities, the countries and the ports' weeks are in files that the search does not load. The build puts
them together, with the words below, in one small file, `data/freight/search.json` in the build folder, made by
`web/scripts/search-file.mjs` from the files of the commit that is built; it is not tracked. Without that file the search has no lanes and
knows the English names only, and its commodities and countries stand in the order of their own lists.

*French names.* They are in the search only: a French word finds the English page. They are typed by hand in `web/src/lib/searchWords.ts`,
those of the countries too. A browser can name the countries in French (`Intl.DisplayNames`), but one that was built without the French
names answers with the code or the English name, without an error, and the country could then not be found. A test compares the table
with the names that Node gives. The file also holds the adjectives of the countries that trade the most ("Australian coal", "blé russe"),
other names of some ports ("Anvers", "Genoa") and of the regions ("Amérique du Sud"), and the short names that charterers use for the
regions of the freight routes (ECSA, WAF, MEG).

*Words with no page.* The everyday words of the trade that have no page and no price series ("petcoke", "cement") are in a table of the
same file, with the pages nearest to them where one helps. The search says that the atlas has no page for them, as it does for any text
that it does not find. The marine fuels (VLSFO, HSFO, MGO) lead to the refined products, whose customs code, HS 2710, holds them
without a split by grade.

### What moves on the map and in the price window

Four movements play once and stop. They are the owner's choice. When the atlas opens they come one after the other: the opening (see "The
opening and the waiting sign"), the lanes and the freight routes together, then the passages under alert.

- **Lanes and freight routes drawn from port to port.** When they first appear on the opening map, and when a commodity is chosen, all the
  lanes and all the freight routes that the map shows are drawn: each line goes from its loading port to its discharge port in 0.9 seconds,
  the largest lanes and the Baltic routes first, and each of the two sets in 2 seconds at most whatever their number
  (`web/src/map/laneDrawRules.ts`). A layer of its own draws each set, in the colour, the width, the dashes and the place of the map's lines,
  which are out of sight meanwhile; the particles run on the part that is drawn. The two sets start together. On a slow connection each of
  them starts when its file is there; the routes of a commodity wait for its lanes. Another year, another zoom, another number of lanes,
  "Show all routes" or a page that closes draws nothing again. Infrastructure and passages appear whole.
- **One voyage.** When a seaborne lane is selected a small ship runs it once, in 3 seconds, after the camera has arrived. Its label names the
  voyage, counts the days at sea, and ends on the distance, the days and the speed that the lane's page prints: both take them from one
  function (`web/src/lib/laneVoyage.ts`). It is a drawing, and its label says so the whole time: the atlas shows the position of no ship.
  There is no ship on a lane that goes partly by land, on one without days at sea or without an assumed speed, and on one that does not lie
  whole in the part of the map that the panels leave free, which happens on a phone and where the price window is open. The ship may pass
  under the edge of the Legend and under the zoom buttons, as the line of its lane does; its label never does. The ship leaves with its lane,
  when another page opens or this one closes, and when the window changes its size.
- **Passages under alert.** The passages that `data/freight/alerts.json` names, whose pages carry the banner of an active disruption, pulse
  twice, once, when the passages first stand on the opening map or beside a commodity's page. The other passages do not move.
- **The price line.** When the price window opens its curves are drawn from left to right in 1.1 seconds, and the last price of each series
  follows the end of its curve. What it shows on the way is always a price of the series, written with the decimals of the last one, never a
  value between two prices (`web/src/lib/priceLine.ts`). The axes, the grid and the legend stand from the start. A change of the period, the
  scale or the series draws nothing again.

None of them runs where it cannot be seen: the lines and the passages wait until the land of the map is drawn, and each movement waits while
the opening of the atlas covers the page. After two seconds of waiting the final state comes without the movement. The passages also wait
while the lanes and the routes are drawn, six seconds in all at most; they do not wait for lines that have not arrived.

A press, a key, the wheel or a touch ends a movement at once and reaches the page as if nothing moved. So do a tab that is hidden, a print, a
device that starts to ask for less motion and, on a device that draws slowly, three frames in a row of more than 120 milliseconds or one gap
as long as three of them (`web/src/lib/playRules.ts`): the final state then stands at once. The movements follow the clock and not the frames,
and nothing of the page changes its place for them. In a tab that is hidden, and where the device asks for less motion, the final state stands
from the start and nothing plays later. Assistive technology is not told of them: the ship, its label and the counted price are hidden from
it, and the last price is read as it stands at the end.

### Which figures a static page prints

A page made at build time says what the app says, with the same functions: a figure is written by `fig()` (`web/src/lib/figureText.ts`,
which the app's `format.ts` re-exports), a key figure keeps the labels and the conversion brackets of `altKpi()` and `exportsLabel()`,
and the line under it is `publisher · year` from `factSource()`, the function the app's key figure prints its own source line with. A
page is not a second reading of the data: it prints a part of what the app prints, under a rule that the registry's own text supports.

**The rule.** A figure is printed on a page only when its source is in the registry (`data/sources.json`), the registry entry is not one of
the publishers the atlas only links to, the entry's licence text states a permission to reuse (`licenceAllows()`, the test the CSV
downloads use: a text that says "terms to be confirmed" is no permission, whatever else it says), the entry is not on the held-back
list, the figure has a year and its value is a number. The rule is one function, `printable()` in `web/src/lib/pageFacts.ts`, and a
test runs it over every entry of the registry. A figure that fails is left out, never printed as a dash, and a page keeps its
description and its link into the app when it loses every figure. A page with no description of its own is not written. Where the
registry changes (a licence is settled, a source is added) the pages follow at the next build.

**What the rule rests on.** The registry quotes the page it rests on, with its address and the date, for the EIA, the USGS, CEPII and the FAO: the EIA's "Copyrights and Reuse" page and the USGS's copyright and permissions page, each read on 25 November 2026 (the
EIA's publications are in the public domain and may be reproduced with an acknowledgment that carries the publication date; the USGS-authored data and
information are in the U.S. public domain, with a request for proper credit); CEPII's page for BACI, as the pipeline saved it on 22 November 2026
(the licence is the Etalab licence 2.0); and the FAO's Statistical Database Terms of Use, as saved on 1 December 2026 (the datasets are
under CC BY 4.0, with additional terms and a citation format). No page that states the terms of the USDA's production data was read, and the IMF's
special terms for statistical data list datasets that do not include PortWatch. The rule does not go beyond this; the held-back list holds the
entries that a licence text names a permission for and that no page read supports.

**The citation the terms ask for.** A registry entry may carry `cite`, the citation in the form its publisher's terms ask for, built by the registry's writer (`update_sources()` of
`pipeline/commodities/build_commodities.py`, with `pipeline/common/cite.py`) from facts the repository records and never from a typed date: the status file the jobs write
(`data/_status/updates.json`), the date a registry entry holds for its page, the meta file of a bulk file, and `pipeline/cache/source_editions.json`, which keeps what a publisher's page or file
header said, with the day it was read and how. Where it exists, the closing line of every page that credits the source prints it in place of the publisher's name
and the licence short name (CEPII's, which is no sentence, as an item of the list "Data: ..."; the FAO's and the EIA's, each a sentence of its own, after the list, word for word and ending with one full stop, in the order of first use; a page whose credits are such sentences only prints them without the label "Data:"), the Sources tab of the About window prints it under the entry and `DATA_SOURCES.md` ends the licence cell with it. A page prints the citation the registry holds when it is built; it moves when the writer is run again
(it is run with the commodity files), not at every rewrite of the status file, and a test asserts its form and its link to the recorded facts, never a date.
A recorded fact describes one edition and is used for that edition only. What is printed, and from which fact:
(1) The FAO, whose terms say that the citation "must follow the following format": "FAO. 2025. FAOSTAT: Crops and livestock products. Accessed on 22 November 2026. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0." The year is the year of the
`Last-Modified` header of the bulk file (31 December 2025 for the crops file, 5 October 2026 for the fertiliser file, read on 2 December 2026 with one HEAD request each and kept, with the header's text, in `source_editions.json`); the day accessed is the day the job
downloaded the files (`last_success` of "faostat"). The header read counts only for a download made on or after its date and not later than the day it was read, because a later download may be a newer edition; the fetcher
(`pipeline/commodities/fetch_external.py`) now records the header of each file it downloads as `state.fao_updated` of that status entry, and from the first download after the reading the citation is built from that record, or not at all when an answer had no readable header.
The status entry that dates the fertiliser file is the one of the job that downloads both files in one run, which the log of 22 November 2026 shows as an "unchanged" run of the whole script, so the fertiliser file is the one held at that date.
(2) CEPII, whose Etalab licence asks for the source and the date of its last update: "CEPII, BACI, version 202601, last update 30 January 2026 (Etalab Open Licence 2.0)". The page of CEPII, saved on 22 November 2026, reads "Last update: January 30, 2026 . See the release notes . This is the 202601 version."; the
version is the one the status file records ("V202601"), and the citation is built only while the recorded version is the one that date describes, so a new version has no citation until its own date is recorded.
(3) The EIA, whose page says that a reuser "should use an acknowledgment, which includes the publication date": "Source: U.S. Energy Information Administration (Mar 2026)". The date is always one the EIA itself gives: the date its own page gives for itself (the chokepoints page, 3 March 2026), or the
`Last-Modified` date of the bulk file of coal (1 October 2026, in the meta file of the Metallurgical coal page). It is never the day the atlas read a file: the international data file (`eia-intl`) has no citation, because the repository records of it only the day it was read and the newest `last_updated` of its series
(the end of its coverage, not a date the EIA gives for the file); no other EIA entry has a citation. The pages of the entries that have no citation print the publisher's name, the licence and the year of the data, and the licence text of an FAO or CEPII entry without a citation says in one sentence that the format is not yet printed and why; so does that of each EIA entry that quotes the request for the acknowledgment with its date, has no citation and no date of the EIA's in its own text, and whose figures the atlas prints (`eia-intl`, `eia-storage-capacity`, `eia-ng`, `eia-refinery-capacity`). An entry whose own text gives such a date (a brief, an article or a report with its date) carries no such sentence.
(4) The World Nuclear Association, whose Data Hub gives the form of the citation of a chart (its page "About the Data Hub", read on 29 December 2026): "World Nuclear Association (2026). Uranium production, by country. Nuclear Energy Data Hub. Data: World Nuclear Association, OECD-NEA and IAEA.
https://world-nuclear.org/information-library/charts/uranium-production-by-country (accessed 29 December 2026)." The year is that of the date the Association gives for the data of the chart and the day accessed is that of the reading, both recorded with the figures (`pipeline/cache/wna_uranium.json`); a reading that did not come from the chart
has no citation. It stands in the Sources tab and in `DATA_SOURCES.md` alone: under the rule above no static page prints these figures, because the terms are still to be confirmed.

**The held-back list.** `HELD_BACK` holds four registry ids, each with the reason and what lifts it. `usda-psd` (USDA): the registry text is
"Public domain (US Government)" with no sentence, address or date read; the id leaves the list when the registry quotes the sentence of the
publisher's own terms page with its address and the date it was read. A test applies that rule to each of the three US ids against the registry
(`usgs-mcs` and `usgs-myb` are not held because their text quotes the USGS's sentence with its address and the date it was read, in either
wording, "read 25 November 2026" or "read on 25 November 2026"), and fails when the registry and the list disagree, so that the list is not
kept by habit. `portwatch`, `portwatch-ports` and `portwatch-port-traffic` (IMF
PortWatch): the owner decided how the atlas reads PortWatch, not that its figures may be printed on pages that a search engine copies;
they stay in the app and leave the list only by the owner's answer. This is a choice made without the owner, listed in PROGRESS.md. What it costs
is counted from the data by `web/scripts/page-facts.test.mjs`, which prints, by source, the figures the pages leave out; no count is
written here.

**Prose.** A sentence is quoted on a page only from a page whose terms the registry carries: an English Wikipedia article (the page then
prints the licence short name, CC BY-SA 4.0, read from the registry's text and not typed, beside the words) or a page of the EIA. The
hosts are one constant, `EVENT_PROSE_HOSTS`, and a test reads it against the registry; a text from any other host is not quoted. The
prose of a passage's limits and of a vessel class's constraints and canal limits is printed only when every page it rests on passes the
rule. A sentence that names a source the rule leaves out stays off the page whatever source stands under it (the data quote one source
inside the sentences of another), and so does a figure of the atlas that its own note says is converted or estimated from such a source.
A route's corridor share that holds a cargo probably counted twice is not such a figure: it is made from CEPII BACI's tonnes alone, and its
note names UN Comtrade only for the tonnage that the second count adds. The share stays on the page with its warning, without that clause.

**Notes by clause.** A note or a warning that the app prints under a figure is printed clause by clause. It is cut at "; ", at " · " (the app joins a figure's note, its conversion's note and its table's warning with it) and after a full stop that ends
a sentence, outside brackets, with decimals and abbreviations ("i.e.", "U.S.", "e.g.") kept whole; the clauses that name a source the rule leaves out are taken out, the rest is printed in the app's words and, when a clause was taken out,
the note ends with one sentence, the same on every page: "One clause of this note cites a figure of another publisher and is not reprinted here." A note of which every clause names such a source is that sentence alone. The names it looks for are those of the held-back publishers and of the sources that are quoted without a stated permission: UN Comtrade, the Office des Changes and OCP S.A. are among them, so a static page says
that eight cargoes of Morocco in 2024 are probably counted twice, whole or in part, with the figures of CEPII BACI, and leaves out what its partners and the two Moroccan publications give. The CSV file of a table does the same (`forFile` in `web/src/lib/rankedCsv.ts`).
A letter flag ("FAO flag: X")
is printed only with a clause that gives its meaning (the commodity's note lists the FAO's flags, a country line does not carry the list), and otherwise goes without a sentence of its own. What is taken out is recorded among the omissions. The sentence
and the cut are in `reprint()` and `clausesOf()` of `web/src/lib/pageFacts.ts`; `web/scripts/page-facts.test.mjs` counts from the data the notes printed in full, in part and taken out.

**What a page prints.** A commodity: its name, family and description, the key figures of its summary with their publisher and year, and
the five largest rows of its production, exports and imports tables. A second value in brackets after a key figure (a conversion to another
unit) is printed with the note that explains it, as the app does; when that note names a source the rule leaves out the figure is printed alone and
the bracket is recorded among the omissions. A row that the atlas estimated or converted says how: the row's own note when it begins "Atlas
estimate" or "Atlas conversion", else the table's note under the table, with the line of the table's source as the app prints it. The warning of a table that is about one country stands on the row of that country, or
under the rows when none of the five is that country's. A passage: its name and kind, the description (its summary, printed with the line of the pages it rests on that the app prints under it, "Sources: ..." with the date each page
carries or the month it was read; the summary is printed only when every one of those pages passes the rule and it names no source the rule leaves out, and a summary that rests on an article of Wikipedia
carries "Text adapted from Wikipedia" with the licence short name; the passage's own source is the credit of its figures, not of a summary it did not give), the banner of an
active disruption that names it, the published flows whose source passes with their period, its physical limits, and links to its
events and commodities; the traffic that PortWatch counts and the atlas's own estimates are not printed. A passage whose summary only says
that it is one of those a held-back source counts prints no summary, and when it then has no banner, flow or limits of its own the page is not
written (links alone do not make a page): it is listed with the code `rule` among the deliberate omissions, and no page, list, sitemap entry or
run of links of the root document points to it. A vessel class: its name and
segment, the size band with the note of the band under it (from its second sentence on when its first sentence is the lede of the page, so that the page does not say it twice; a sentence of it that names a source the rule leaves out is not printed) and, when its own source passes, the typical size, the assumed laden speed, the constraints and canal limits whose
pages pass, the first sentence of its notes, and links to the routes it serves (a page whose printed words quote an article of Wikipedia, "Wikipedia, Oil tanker", names Wikipedia with its licence short name in its closing line; the data record no month of reading for such a quotation inside a band the atlas set itself, so none is printed); the Baltic Exchange's standard vessel and typical size are
left out because that source fails the rule. Every page that prints a figure ends with one line that names the publisher and the licence short name of each
source of its figures, in the order of first use; every page has a link into the app at the address the app itself writes for it.

**The description** that a search engine shows is built from fields by one function, `metaDescription()`: an ordered list of candidates,
of which the first that is 50 to 200 characters is used. No candidate is cut inside a sentence, a sentence that holds a number is not used
(a number is not printed without its source on the same page), and the last candidate of each kind is made of the labels the page prints.
The words "with sources and years" are written only when the page prints at least one figure with its source and year; a page of a summary
and links says so ("summary and related events and commodities"). A name too long for any candidate gives no description, and the page is not written.

*What is not claimed.* That a search engine will index these pages, or in what order or when, is not known and is not claimed. Which
pages are written depends on the data and on this rule at the time of the build.

### The static pages

The build writes one static document for each commodity, each passage, each vessel class, each route, each event and each country that has a page, three lists (of the routes, of the countries and of the events) and a sitemap that lists them. Which kinds exist, and
which do not: lanes do not (thousands of near-identical pages, whose substance is on the page of their route and of their commodity, and which no
search names), nor do the infrastructure assets, the status board or the prices (live data, and the terms of some of it are the least settled of the
site). Pages for routes and events are written in the same way (see "Route and event pages and the two lists"), and those for countries too (see "Country pages"). A page is not a second interface: it prints a part
of what the app prints for the same page, with the functions the app uses, and links into the app.

**What a page holds.** Its name, with a kicker in the words the app's own heading uses; its description; the banner of an active disruption that
names a passage, first; its figures as a list of tiles (a label, the value, the line `publisher · year` and the note the app prints with the figure),
each with the path in the data it was read from, so that a test can find it again; the pages it relates to, as links where the page exists and as
names where it does not yet; one link, "Open on the map", at the address the app writes for the page; and a footer: a closing line that names the publisher and
the licence short name of every source of its figures, the link to the notice and the author of the atlas. The rule that decides which figures are printed is the one of "Which figures a static page
prints", by reference: the page never prints a figure that rule leaves out. A page holds no script (but a block of structured data that names the page
and its place under the site and claims no licence, author or date), no font file and no image, and one stylesheet whose colours are read from
`tokens.css`; the titles take a system serif stack. Its head names the picture that a shared link shows, with its type, size and words: the site's own
(`web/public/og.png`), by the tags of the root document as they stand there.

**The addresses.** A page is `<kind>/<slug>/` under the site's address, with the kinds `commodity`, `passage`, `vessel-class`, `route`, `event` and `country`; the slug is the
page's id made of lower-case letters, digits and hyphens (a country's is its name made the same way, and its ISO code when two names collapse), one for each page of a kind. Its canonical address is itself, and is the one the sitemap
lists; the site's address is read from the root document's own canonical link and its name from the root document's `og:site_name`, never typed. The
app's addresses, with the `#`, keep their meaning. The root document lists the commodities, the passages and the vessel classes as runs of links inside its `<noscript>` block, and the three lists in a run of their own. The build makes the
pages from the tracked data of the commit it publishes and stores nothing between two builds. A page whose data lack what its kind needs, a description
or a file, is not written, and the build says so in one line for each page; the build does not fail for the pages.

*What is not claimed.* That a search engine reads the links of a `<noscript>` block, indexes the pages, or in what order or when, is not known and is
not claimed: the sitemap is the second way in, and a search engine finds it only if somebody submits it (a choice of the owner's account, not made).

### Route and event pages and the two lists

**A route page** says where a route goes and what it carries, in the words the atlas gives the route itself. Its name, with the code in front of it for a
Baltic benchmark ("C3 · Tubarao – Qingdao"); the kicker the app's page prints; a sentence made of its vessel class, its cargoes and its two regions; the
regions and ports it joins (the ports one after the other with a comma, as the app writes them); its vessel class, its cargoes (named as the app's chips name them: a corridor of one customs group takes the group's name) and
the passages it crosses, as links to the pages that exist; the corridor shares and the first and the last year of the corridor's volume, each with the
source and the year it carries and the note the app prints under it (a volume the atlas estimated says "Atlas estimate" on its source line, as the app's does); and the route's own notes and cargo note. **What it does not print, and why.** The
notes and the cargo note are printed only when the route's own source passes the rule of "Which figures a static page prints": the notes of a route that
rests on the Baltic Exchange, on its circulars or on a press item are left out, because the Baltic Exchange's terms restrict the reuse of its content (its
definitions stay in the app) and the terms of a press item are in no registry entry. A route whose notes name a source that rule leaves out is printed
without them. Nothing of a benchmark's definition, parcel size or duration, nor of its status, its stand-in trace or its discontinuation: a discontinued
route and a stand-in trace are written like the others and print nothing of either. No distance and no laden days, because they rest on a routing
network whose terms the registry says are to be confirmed; they stay in the app, which a visitor reaches through "Open on the map". No rate and no index
value. These are choices made without the owner, listed in PROGRESS.md.

**An event page** prints the event's title, its kind and its dates, what happened and its impact, the passages, routes and countries it names (links
where the page exists, names where it does not), the source it points to and each other page the event links, and the line "Text checked against its
source on" with the date of the check. The text is the atlas's own words adapted from its source, and it is printed only when the source is on a host
whose terms the registry records: English Wikipedia and the pages of the EIA. The page says the text is adapted from Wikipedia, with the licence short
name read from the registry's text, and names Wikipedia's licence in its closing line, whenever its main page is an article of Wikipedia, one of its other pages is, or its own
words name Wikipedia; the description says that the page holds the date of its check only when the page prints that date. An event whose source is on another host has no page, and the build says so in one line
that names the host; an event whose title or summary names a source the rule leaves out has none either, and an impact or a link label that names one is
left off its page. Nothing on an event page depends on the date it is built: the app adds to the same words the clause "(more than 90 days ago)" when the
check is old, which depends on today's date, and a static page, which must say the same whenever it is read, never carries that clause.

**The lists.** `routes/` lists every route page, grouped by vessel class in the order of the app's class list, and `events/` every event page, newest
first, each with its kind and its date. A list holds exactly the pages that exist, has its own title, description and canonical address, is in the sitemap
and is linked from the root document: the hundreds of pages are reached through the lists and through the pages that link them. A page that is left out
of a run is in none of the lists and is linked by no other page.

### Country pages

**A country page** says what the atlas records of a country's trade and production, in the words and with the figures of the country's profile in the app. Its
name, with the kicker "Country" and the country's region; then up to three blocks, under the headings the app's own country page uses: Exports, Imports and
Production, share of world. Each block holds up to five lines of the profile's own list. A line is the name of the commodity (as the app names the line: the
label the profile gives it when it gives one, else the catalogue's name, and a link to the commodity's page when that page exists), its value and unit as the
app prints them (a figure that the atlas estimated is rounded to two significant digits and says so), its share of the world, what the tonnage measures
and the table it belongs to when the profile says so, and, under it, the publisher and the year exactly as the file gives them (a market year such as
2026/27 is printed as it is). Under a line the page also prints, in the app's words, what the app prints visibly under the same line: the line's own note (for an
estimate, its method) and the warning of its table (for gold, silver and the platinum-group metals, and for refined products, that the ranking is of customs trade and
not of mine supply or refinery output); what the app gives only in a tooltip is not printed. The page of a country whose cargoes customs data probably count twice (Morocco, section 1) prints first, under
"Figures probably counted twice", the app's warning that names them, with the sentence that the declarations it rests on are in the application, and each of their lines says "probably counted twice". A text of that kind that names a source the rule leaves out is not printed
and is recorded as left out (see "Notes by clause" above); the words of the app that point to a place a page does not have are dropped and the rest of the sentence stands: "see the notes of the page", "(see the notes on the commodity page)" and "(method in the About window)", and the clause "which each row's note gives" of the tables of gold, silver and the platinum-group metals, whose row notes the app shows as a tooltip. The page ends with the line that names the publisher and the licence short name of every source of its lines and a link
into the app at the address the app writes for the country. No page has a script, a font or an image.

**Which lines.** The lines of a block are the first five lines of the profile's own list, in the order the app gives them (the file's order: the app's country page
shows the same list and folds it after eight lines). The page never takes a later line to fill the place of an earlier one, so that no block shows small lines in place of
a larger one that the rule leaves out. A line whose source passes the rule of "Which figures a static page prints" is printed with its value, its share, its source and its
year. A line whose figure the rule leaves out keeps its place and is printed by its name alone (a link to the commodity's page when it exists), with the statement "Figure not
reprinted on this page" where the value stands: no value, no share, no year and no publisher. When the profile's list holds more than five lines, the block ends with one line that
says that the list goes on in the application ("the application" is a link to the country's page there) and gives the number of lines it holds. The order is the pipeline's, not a ranking
the page makes: the headings say nothing of size, and no word on a country page says "largest", "top" or "main". The words of the description say that the page holds lines of exports,
imports and production, figures with sources and years, in the order of the app's country page, and name the blocks the page has. A line of the atlas itself that its own profile, its own note or the
notes of its commodity's table say was made from a source the rule leaves out (a conversion of a held-back source's production figure) is left out with that source. A line of the atlas that is
no conversion carries the word the app's source line gives it ("Atlas estimate"), and a line the atlas estimated prints its own note, which gives the method and the inputs, after the share
and the basis, as the app does under the line, unless that note names a source the rule leaves out. Nothing else of a profile is printed: not the value of a line in USD, its world rank, its
history, its other warnings, the consumption, reserves, stocks and capacity tables, the goods outside the catalogue, the balance, the basket of all goods, the freight block, the infrastructure, the
operators or the companies; their sources are mixed and several are press or company pages.

**Which countries.** An entry of the index has a page when at least one of the first five lines of its lists passes the rule: a page of names alone, with no figure, is not written. A profile that says the atlas has no
data for the country, a profile with no line of exports, imports or production, a profile whose first five lines of every list fail the rule, a profile file that cannot be
read and a name too long for a description each give no page and one line in the build, `::warning::static pages: country <ISO code> left out: <reason>`.
The aggregate of the European Union has a profile file and no entry in the index: it has no page. The list `countries/` holds the pages that exist,
grouped by the region of the index; an event or a passage links a country's name to its page when the page exists and prints the name when it does not.

**What the held-back sources cost the country pages.** The lines of USDA, which the rule holds back, are a large part of the lines of agricultural
exports and imports and of crop production; the country pages are therefore thinner than the app's: a held-back line stays in its place by its name and its figure is in the app. `web/scripts/page-facts.test.mjs` counts from the data, by source,
the lines kept by their name and the lines that would be printed if the registry quoted the USDA's terms; no count is written here.
When an id leaves `HELD_BACK` its lines come back by the same rule, with no change to this code. This is a choice made without the owner, listed in PROGRESS.md.

*What is not claimed.* That the five lines of a block are the most important for the country, or the country's largest, is not said and not claimed; that a
search engine indexes these pages is not known.

### What the load leaves

The first view asks for fewer files than before and asks for them sooner, but it is not the smallest load the page could have. What is left, on purpose, is
this, so that a reader of the checks does not take the list of the first view for a list of what is needed:

- **Files asked for at the start that nothing removes.** The Route finder is mounted while it is folded, so `pairs/coal` and `caveats` are asked for; the
  History bar asks for `alerts`; the whole of `routes.json` and `chokepoints.json` are asked for, because several readers (the layers, the panels, the search)
  need the full objects, and a lighter file would be a second reading of the same data. Taking them off the first view would gain less than the overview
  file did and would change when the panels learn what a route is.
- **A page opened from a link.** A starting address other than the default view asks for nothing early (`OTHER_STARTS_ASK` in `firstViewPlan.ts`): its lane
  files, its assets and the files of its own page are asked for by the layers and the page when the state needs them, as before. The overview file is used
  only by the default view.
- **The overview and the full files can disagree for a few minutes.** The host serves the data files with a short cache lifetime, so a visitor can hold an
  overview file from one publication and a full lane file from the next. The overview draws itself from its own content and never mixes lanes of two
  publications; a tooltip opened after a click reads the full file, which may be the newer one.
- **The stylesheet and the map engine.** The stylesheet is one file and the map engine is loaded with the page, not after the panels: neither was changed. A
  lighter stylesheet, a font preload (which was measured and moved the first text later) and a map engine loaded after the panels were looked at and are not
  built; nothing in this section depends on them.
- **No cache in the browser.** Nothing is kept between two visits: no service worker, no stored copy of a data file, no version in the data addresses.
- **Pages the build does not write.** A page for each lane, for each asset (port, terminal, mine), for the prices and for the status board is not made. A
  lane is reached through its route and its commodity; the asset pages are the owner's to decide, and they would carry the terms of the World Port Index,
  which are not settled.

### What is not claimed

- That a search engine reads the links of a `<noscript>` block in the first document, that it indexes the static pages, or in what time. The pages are listed in
  a sitemap and linked from the root document and from each other; the sitemap is found only if somebody submits it in a search engine's webmaster tools, and a
  project site cannot publish the `robots.txt` that crawlers read. Whether, and when, a page is read and indexed is the search engine's own decision.
- That the figures of the first view hold on any other connection, any other server or any other browser than those they were measured with. They compare two
  builds run one after the other on a local server (HTTP/1.1) under one throttle, on a machine shared with other work; they are not a promise about the public
  site. The measure on the public site is made after publication, by a person, in a browser.
- That the host compresses the geographic data files. It was read, on 1 December 2026, on the public site as it stood at the eleventh release, by a request that
  accepts gzip: `data/infrastructure/mines.geojson` and `data/infrastructure/ports.geojson` were answered with `content-type: application/geo+json` and
  `content-encoding: gzip`, over HTTP/2, with a cache lifetime of ten minutes, as the `.json` files of `data/` were. It was not read again on this release, and
  it is the host's to change.
- That a page of the static kind carries every figure the app carries. It carries those whose source the licence rule lets through, and says nothing of the
  others (see "Which figures a static page prints"); the app remains the complete reading.
- That a page and the app agree at every moment. The shared functions and the tests of the facts of every kind make them agree on what is printed, and a
  script run by hand compares a sample of each kind with the app in a browser; but both are made from the data of one publication, and a visitor's browser may
  hold a data file of an earlier one for as long as the host's cache lifetime.

*Assumptions, named as such.* The pages are made from the data of the commit that is published, so that a page and the app of the same publication read the same files.
The list of the first view is the list the layers ask for, read from their source by a test; a layer that asks for a new file at the start fails that test until the
list is changed on purpose. The slow profile of the measures is the audit's, an assumption about a typical weak phone and not a measure of the site's visitors: the atlas
stores nothing and counts nothing.

## 23. The season: pace, climate, rivers and what they are not

*What the counts are.* The weekly inspections on the wheat, corn, soybeans and sorghum pages come from the yearly files of the Federal Grain Inspection
Service of the USDA (`CY<year>.csv`, listed at <https://fgisonline.ams.usda.gov/ExportGrainReport/>; registry entry `usda-fgis`). A file has one row for
each certificate of an inspection of grain for export, by the calendar year of the certificate's date, with the grain, the marketing year, the Thursday that
ends the week of the certificate, the date of the certificate, and the weight in metric tons and in pounds. The atlas adds up the metric tons of every row
of the four grains (all carriers and all service types of the file; the codes of the listing page's carrier table are 1 to 8, ship, rail in three kinds,
truck, barge, container and other) by grain, marketing year and Thursday, and by calendar month, and keeps only those sums
(`pipeline/cache/fgis_weekly.csv`, `pipeline/cache/fgis_monthly.csv`): no row, destination, port or carrier of a file is kept for the pages or shown, and
the files themselves are never part of the repository, apart from a cut that the tests read (`pipeline/tests/fixtures/fgis_sample.csv`: 112 rows of the
files of 2025 and 2026, eleven columns of each, with no destination and no port). The first load keeps the files under `raw/fgis/`, on the machine that made
it, and the weekly step saves the file of a year in a temporary folder that is gone when its run ends. `pipeline/season/fgis.py` reads them; it refuses a
file that lacks a named column, that is a web page saved as a file, whose tonnes differ from its pounds (converted at 2,204.62 pounds to the tonne) by more
than the tolerance written next to the constant in the script, that holds fewer than half the rows its cache holds for the same year, or whose latest
Thursday is older than the cache's. Rows of one calendar year replace the cache's rows of that year and are never appended to them; a year's file is read
again only when the listing's "last updated" text of the year has changed (the text is kept as the page gives it, with no time zone, and compared for
equality). The counts are inspections, not sales and not customs exports: a certificate is not a loading, and the files say nothing of what the service
types (IW, I, PS) and the shipment types (BU, SA) mean, which no page read defines.

*When the files are read.* The weekly update of the prices reads the listing page of the service on its two runs of the week (Wednesday evening and Thursday morning, UTC), in a step of its own after the prices. The page gives, for each year, a "last updated" text; the atlas keeps the text it saw when it last read the year, and asks for a year's file only when the text is not the same (and, in the first days of a calendar year, for the file of the new year when the page names it; a file the service does not have yet is not an error). The texts read so far for the three newest years all fall on a Monday, so the Wednesday run is expected to find the week that ended on the Thursday before, and the Thursday run, as a rule, to find the text unchanged and ask for nothing more; the days on which the service rewrites its files are not stated on the page. The three cache files and the four pace files are written together, and only when every file asked for passed its checks: a file that is not what was read before (a column gone, a web page in place of the file, fewer than half the rows the cache holds for its year, a latest Thursday older than the cache's, tonnes that disagree with pounds) leaves all seven files as they were and is recorded as a failure of the source, whose message says which check refused it. A week that is not read, for that reason or because the host did not answer, is not filled: the pace block goes on showing the latest Thursday it has (`through`, which the freshness table of the About window gives as the date of the data), and the table marks the source late once that date is older than its limit; the weeks are added at the next run that reads the file. The guard that compares each update with the last commit refuses a pace file that has a shorter marketing year, a `through` that went back, or a year that is gone, and accepts a revision of values.

*The week.* A week ends on a Thursday. Week 1 of a marketing year ends on the first Thursday on or after the year's first day (1 June for wheat, 1 September for
corn, soybeans and sorghum, as the USDA counts the years of those crops), and week *i* ends 7 (*i* - 1) days later. The first week holds seven days of
the year or fewer (fewer unless the year's first day is a Friday, as 1 September 2023 was), and so does the last week of the year before: when the first day is
not a Friday, the files split that week between two marketing years by the date of the certificate, so that one Thursday carries the certificates of two marketing years. A week can also hold certificates of two calendar years (the week of New Year), so one Thursday can be found in the files of two calendar years. The cache holds the sums for each calendar-year file and the pace files add them. A week in which the file has no
row of a grain is 0: it is a week with no inspection of that grain, not a gap, and a cumulative total stands still in it. `through` is the latest Thursday of the
whole latest file, all grains together, and is kept in `pipeline/cache/fgis_meta.json`; every series runs from `first` to `through` (a year that has ended, to its
own last Thursday, the first Thursday on or after its last day), so that the series of the four grains end on the same date and a grain that is quiet in the
latest week is not read as one that stopped. Nothing is stored after `through`. A marketing year is listed when its first day is on or after 1 January of the
earliest year of the cache, so that a year whose first months are missing is not shown as complete; it is `done` when `through` is on or after its last Thursday.

*The shares of the months.* `months` in a pace file is the mean, over the five latest complete calendar years of the monthly cache, of the share of each
calendar month in the year's inspections of the grain, rounded to one decimal so that the twelve values sum to 100. A year is complete when all twelve months
are present and it is before the year of `through`. The shares are derived by the atlas from the dates of the certificates; they describe when certificates were
dated, not a crop calendar or a loading season. The gap between these counts and the USDA's export figures of the same marketing year is computed where the two
are shown together, not written here.

*The months strip, and what the other exporters' pace lacks.* The strip of months under the block of each of the four pages is the `months` of its pace file, derived by the atlas from the dates of the certificates and not published by the USDA, so it carries the word "derived" in its title. The same weekly pace of the other large exporters is not shown, for reasons read on 2 December 2026: Canada's file on the site ended at week 9 of 2026-27 and the host reset the connection, the European Union's weekly trade is an interactive dashboard that gives no file, Brazil's Comex Stat is licensed CC BY-ND (no derivative of its data may be shared) and is not used while that licence stands, Malaysia's board reserves its rights over its figures, and Australia's statistics office was not reached. None of the five is shown, estimated or filled from another series.

## 24. Passages and risks at sea

This section describes what the atlas shows on the passage pages beyond the traffic of the weekly chart and the cargo of its mapped lanes.

**The EIA's quarterly rows** (the rows of `shares` of `data/freight/chokepoints.json` whose source is `eia-steo-security`) are the EIA's analysis of tanker
tracking, read from its "Global Energy Security Data", the supplement released on 16 November 2026 to the Short-Term Energy Outlook. They are not a customs
statistic and not a canal statistic: no customs office and no canal authority counted these barrels or cubic feet, and a canal authority's own figures (the Panama
Canal Authority's transits of a fiscal year, for instance) are another count that the page names with its own source. Table 2 gives the total oil through eight
passages and Tables 3 to 10 give, for each passage, its total, its crude oil and condensate, its petroleum products and an LNG row; the atlas shows the totals of
Table 2 and the LNG row of Tables 3 to 5 and 7 to 10, never the crude and product rows, the world's supply or the older quarters. The page is read by hand with
`pipeline/freight/read_eia_security.py` into `pipeline/cache/eia_steo_security.json`, which keeps only the cells that a row names; the reading checks the whole of
every table, that each table has the six quarters of Table 2 and that the total of each passage's table equals Table 2's row for the same passage, and
`build_freight.py` copies each cell into its row, so that no figure of these rows is typed. The Danish Straits' row excludes the Kiel Canal: the page's footnote a reads
"The Danish Straits do not include flows through the Kiel Canal.", and the row's note says so in the atlas's words. Panama's oil row carries the source
line of Table 2, which names Vortexa tanker tracking and Panama Canal Authority data; the page's text on the chokepoints says that the volumes of the Panama Canal are "EIA estimates based on
Vortexa data" and that "In previous EIA publications, data for the Panama Canal were sourced from the Panama Canal Authority", and the atlas reports both texts without choosing between them;
its LNG row (Table 9) is under the source line of Vortexa tanker tracking only. The
Turkish Straits' row is the table's row for the Turkish Straits (Dardanelles), and the passage's page covers the Bosphorus and the Dardanelles. The Suez oil row is
the canal and the SUMED pipeline together and the Suez LNG row is the canal alone, and each note says so. The EIA writes that tanker tracking data for the 2026
volumes of Hormuz "are being revised frequently": the Hormuz rows of 2026 carry that sentence. A dash is no figure: Table 6 gives the Bab el-Mandeb's LNG as a dash
in four of its six quarters, including the latest and the same quarter a year earlier, and the EIA does not say whether a dash is zero or a missing value, so the
atlas reads a dash in an LNG row as no figure, which is never zero, and the reading stops, naming the cell, if a row names a dash cell. Bab el-Mandeb has no LNG row
for that reason, and a dash in an oil row or in Table 2 is a refusal of the page. LNG is in billion cubic feet a day, the unit of the row's own label, and is never
converted to tonnes or barrels. The quarters shown for the passages added here are the latest quarter of the table (3Q26) and the same quarter a year earlier
(3Q25), so that the "Before" line of a row compares a quarter with the same quarter of the year before; the four passages whose oil rows were shown first keep their
rows (2Q26 and 3Q26, and 4Q25 for Hormuz), and three of them (Hormuz, the Suez Canal and the Cape of Good Hope) show the LNG of 3Q26 and 3Q25 beside them; the Bab el-Mandeb has none. The yearly breakdown by ship type under each "Calendar years" line of a
passage page (tankers, dry bulk, containers and other, in Mt, at three significant digits) is PortWatch's estimate of the trade volume carried, read from
`annual.vol` of the passage's weekly file; the four types add up to the year's total within 0.5% plus 0.01 Mt, and a passage whose file lacks `annual.vol` prints the
first line only.

**Official notices** (the block "Official notices" of the Panama Canal and Suez Canal pages) are dated sentences of the atlas about a page of the canal's own authority,
each with the page's address, the page's name and the date the page carries, or the month the atlas read it when the page carries none. They are kept by hand in
`pipeline/freight/passage_notices.json` (a passage id, then up to six records, newest first by the date of the page), checked by
`pipeline/freight/build_passage_notices.py` and written to `data/freight/passage-notices.json`, which a passage page fetches when it opens (the list of the first view
does not load it). A record has a kind (`statistics`, `operations`, `listing`, `season` or `link`), a text and a page (`s`, `url`, `label` and exactly one of `y`,
`published`, `updated` or `read`, as the pages of `PagesLine`). The build stops, naming the record, when the source id is not in the registry, when the host of the
address is neither the registry entry's own nor named in its licence text, when a date is not a real day (or month or year) or lies after the day of the build,
when the list is not newest first, when a text holds one of the words that make a sentence read as the state of the world today (current, currently, now, latest,
until further notice), or when a text of kind `link` holds a digit: a link says what a page holds and prints no value of it. A notice says what the page said on its
date, and the block never says that this is still so.

What the two pages hold. For the Panama Canal, the Authority's advisory of 2 December 2026 on the maximum authorized draft of the Neopanamax locks (49 feet, 14.94 m, from
27 December, with the reasons the Authority gives) and the Authority's results for its fiscal year 2026 (13,951 transits, with the 13,404 of the year before, and 521
million PC/UMS tons, with its share through the Neopanamax locks); the transits are also the `trafficRef` of the page (fiscal year 2026, the Authority's own figure,
beside PortWatch's weekly count, which counts the calendar year). The tonnage is in the Authority's own unit (PC/UMS tons) and is not converted to tonnes of cargo.
Two links, to the Gatun Lake indicators page and to the tolls page, state that those pages hold water levels and tariff documents; the Gatun page asks for the
Authority's written consent before any copy or display of its content, so the atlas shows none of its values, and it shows no toll. For the Suez Canal the
block holds two links only (the navigation circulars and the navigation statistics pages): the Authority's web server refused the atlas's reading of the circulars and of
its robots file, the atlas did not try another route, and it prints no value and no rebate of the Suez Canal. The licence of the three registry entries (`pca-stats`,
`pca-notices`, `sca-notices`) says what is taken: a dated fact and the page's address, in the atlas's own words, with no shared run of more than five words with the
page (`test_passage_notices.py` compares each text with the quotations of its page (the few sentences relied on, in `pipeline/tests/fixtures/passage_notices_quotations.json`)
and, on a machine that holds the saved pages, the quotations with the pages).

The two counts of transits are not one. The Authority's transits are all the vessels that went through the canal in its fiscal year (October to 30 September), and
the Kpi of the page prints them with that year and the Authority as source; PortWatch's transits are the calendar-year count of the ship types it counts, and the
weekly chart and the "Calendar years" lines print them with PortWatch as source. The page names each count beside its figure and does not subtract one from the
other. No Gatun Lake level and no toll value is printed: the Gatun page asks for the Authority's written consent before any copy or display of its content and calls
its content an estimate for information, and the tolls page states no terms of reuse; the atlas links both and says what each holds. The Suez statistics are embedded
reports with no table and no file, and the atlas does not look for the data behind the viewer.

*Looked at and not used* (page, day read, reason). The Authority's news listing (read on 8 December 2026, its five newest posts): the posts of 26 November (a pilot
auction round) and of 26 and 29 October (the advisory board meeting) are not used: the listing gives their titles only, and the atlas did not open them; the post of 2 December and
the one of 21 October are the two records above. The Gatun Lake indicators page (1 December 2026): its water levels, as a dashboard and as files, are not shown (written
consent asked). The tolls page (1 December 2026): no toll value is shown. The Suez Canal Authority's home page and statistics page (1 December 2026): nothing is taken; the
statistics are embedded reports. The Suez navigation circulars page and the robots file of the Suez Canal Authority's site (8 December 2026): the server answered
403 to each request, the atlas asked once and did not ask again, and used no other route, so no circular and no rebate of the Suez Canal is printed and the block holds
links only. Pages of these two authorities read later are added to this list.
