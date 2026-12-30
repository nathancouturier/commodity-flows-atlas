# Changelog

What a visitor sees changed on the site, release by release, newest first. The weekly and monthly data updates are not
releases: the About window's "What changed" lists them. What is open is in
[`PROGRESS.md`](PROGRESS.md), which links to the full account of the releases up to the twenty-second.

## Release 23 (2026-12-29)

### Added
- A new logo, the dividers: the tool that measures a distance on a chart, which also draws the A of Atlas. It stands in the top bar,
  in the browser tab, on the home screen of a phone and on the picture of a shared link.
- Six short animations. When the site opens, the logo draws itself and takes its place in the bar. Every lane and every freight
  route on the map is then drawn from port to port. Only the passages under alert pulse, twice. When a lane is
  chosen, a ship runs it once while the days at sea count up: a drawing, not a live position. The line of a price is drawn from left
  to right. While a page loads, the logo repeats its movement. A click or a key ends each of them at once, and none plays on a device
  that asks for less motion.
- Ports: when no page names the port of a cargo, the lane, the route and the country page say "Port not known", where a port
  chosen on the map was named before. The line still goes to a point of the coast, so that the distance can be read.
- Exports of the United States: the lane loads at a port of the customs district that ships the most of the cargo to that
  buyer, with its share; when no district has half of it, the page gives the two largest.
- Imports of the United States (since 30 December 2026): in the same way, the lane ends at a port of the customs district that receives the most of the cargo
  from that seller, with its share. Every lane of a cargo used to end at one port, whoever sold it: the crude oil of Iraq, Brazil and Guyana now lands in
  California, which took more than half of each in 2024. Guyana's is drawn as two voyages, one on each side of Panama, which a large part of it crosses by pipeline.
  The smaller trades that the map does not draw follow the same records where these hold enough of them, 405 trades and 46 million tonnes in 2024: the Route finder
  lands the crude oil of the United Arab Emirates at Richmond, in California, where it said Houston, and that of Libya at Newark.
  The page of the United States gives the customs districts of its imports under their ports, as it does for the exports.
- Lanes of the United States whose coasts do not cross the same passages (since 30 December 2026): a small table gives the share of the trade that has to cross each passage and
  the share that may. The page of the passage prints the tonnage of that part and of what it is a part ("part of 23.7 Mt").
- Trade between two mainland countries of the European Union: the part that goes by sea, from Eurostat's port statistics, for the
  bulk cargoes and steel that these statistics count. Where they say nothing, the page reads "sea or land not known" and the map draws no ship.
- Pages of the passages: the countries that export and import the cargo that crosses, and the largest lanes, with what has to cross apart from what may.
- Companies: 14 shipbrokers, 15 charterers and 23 owners of dry bulk ships, each with the page and the year of its figures. A list of more than six
  companies opens on six rows.
- Search: French names of the commodities, countries and passages, with or without accents, and trade words such as bunkers, VLSFO, HSFO and
  MGO. When the atlas has no page for a word (petcoke, cement, ethanol, methanol, woodchips), it says so and gives the nearest pages where there are some.
  The lanes are in the search too.
- Links: every static page of the site now carries the atlas's picture for the preview of a shared link.
- Cuba (since 30 December 2026): its main sites, where the map had the Moa nickel mine alone: the zinc and lead mine of Castellanos, the nickel mine and the nickel plant of Punta Gorda, the oil
  fields of the north coast, the refineries of Cienfuegos, Havana and Santiago de Cuba, and the ports of Mariel, Havana, Matanzas, Cienfuegos, Santiago de Cuba and Moa, with their weekly ship traffic. The pages also say
  what is known of each site in 2026: several are stopped, or run below their normal rate.
- Main ports (since 30 December 2026): Helsinki, Pointe Noire, Samsun and Southampton are back on the map. This release had first left them out, because no lane named them any more; a main port of its
  country now stays, whatever the lanes. New on the map: Port Elizabeth, in South Africa; the oil terminal of Djeno and the two floating LNG plants of Congo; the LNG terminals of Bahia, Santos and Barcarena, in Brazil.
- Port pages (since 30 December 2026): 33 more have the block of the World Port Index, with the depths, the kind of harbour and, where the publication gives one, the largest ship: 238 ports in all, those of Cuba among them.

### Changed
- Map, opening view: every layer is drawn again, the lanes, the freight routes, the passages and the infrastructure. The names of
  the countries stand over the lines and the icons while nothing is chosen.
- Map (since 30 December 2026): a click on empty sea also clears the commodity chosen, as it closes the page of a country or of a route. When such a page is open over the map of the
  commodity, the first click closes the page and the next one clears the commodity. The sea beside the legend takes the click too: the empty part of the box around the legend no longer
  stops it. A click that closes the list of the Search or a menu of the prices takes nothing else away.
- Ports of loading and discharge: pages read in December 2026 now name the port at 91% of the tonnes at the two ends of the lanes; it was 67%.
  Among others: wheat for Japan leaves from Kalama and not from New Orleans (4,329 nm, it was 9,228), Moroccan phosphoric acid from Jorf
  Lasfar, manganese and bauxite of Ghana from Takoradi, phosphate of Peru from Bayovar, phosphate of Egypt from the Red Sea.
- Pages of the passages (since 30 December 2026): a trade of the United States counts by the share of each of its coasts, from the customs records of its ports. At least 21.3 million tonnes of
  crude oil passed Cape Horn in 2024, where the page said 6.9, and at least 77.8 million tonnes of dry bulk the Panama Canal, where it said 84.1.
- Lanes with several ports (since 30 December 2026): the page and the Route finder name the passages of the voyage that the map draws, then those of the voyages to the other ports.
- Country pages (since 30 December 2026): the passages of a cargo have their "up to", counted as on the page of the passage. Where that page caps its own at IMF PortWatch's count of all ships,
  the country page gives none and says why. A passage that part of such a cargo may cross is named even so, with no share: the crude oil of the United Arab Emirates can load on either side of the
  Strait of Hormuz, and its line now names the strait.
- Country pages, key figures (since 30 December 2026): they scroll with the text, as on the other pages. On a phone, with the panel at half height, the text of the United States has three
  times the height it had. The page no longer jumps while it loads, and the next country opens on its key figures, not where the text of the last one was left.
- Guatemala (since 30 December 2026): its port statistics now choose the ports of most of its lanes. The corn, wheat, rice, soybean meal and oil, steel and fertilisers that it buys land at Puerto Quetzal, on the
  Pacific, where those of the Atlantic side were drawn to the Caribbean coast: wheat and soybean meal from the Gulf of Mexico have to cross the Panama Canal. Fuel, coal, corn, rice and fertilisers
  can also land on the Caribbean coast, at Santo Tomas de Castilla (and Puerto Barrios for the fuel). Its sugar leaves from Puerto Quetzal, whoever buys it, and its nickel
  ore from Santo Tomas de Castilla.
- Colombia (since 30 December 2026): its sugar and its coffee load at Buenaventura, on the Pacific, where the page said "Port not known" for most of them; the coffee can also leave from
  Cartagena. The corn, soybeans and soybean meal that it buys on the Atlantic side can also land at Buenaventura.
- Crude oil from Mexico (since 30 December 2026): what lands in California and in Peru loads at Salina Cruz, on the Pacific, and crosses no canal. What China, Japan, South Korea and Taiwan buy can also load
  there.
- Iron ore from Peru and Chile to China: Capesize ships, where the lanes said Supramax and Panamax.
- Pages of the commodities and of the passages: they open on the key figures, the largest exporters and importers and the main lanes; the rest is folded and opens
  with one click, and each note on method is printed once. The pages of Hormuz and of crude oil open at less than half of their former length.
- LNG: the ten largest exporters are ranked on GIIGNL's figures for 2025. The United States comes first with 109.1 million tonnes, 25.5% of the world
  total, before Qatar and Australia. The customs figures stay under the ranking.
- Search: results that match a word equally well stand in the order of their tonnage.
- "West Africa" is now the coast from Dakar to Douala only: Morocco, Mauritania and the coast from Kribi to Angola have their own names in the routes.
- Monthly update: when the new file of one source fails the checks, only that source keeps its previous figures. Until now, one refused file held back the new
  figures of every source.

### Corrected
- Morocco's trade in fertilisers and sugar (since 30 December 2026): the pages now say that the tonnage of 2024 is probably counted twice, whole or in part, for two cargoes that Morocco imports and
  six that it exports. Its partners declare about half of what it does, or less. Counted once, in million tonnes, its declaration to UN Comtrade gives 8.29 of sulphur where the atlas has 12.8, 1.85 of
  ammonia (3.56), 3.94 of DAP (6.25), 3.76 of MAP (4.89), 2.6 of superphosphates (3.54), 2.21 of phosphoric acid (3.11), 1.12 of two-nutrient fertilisers (2.02) and 0.66 of sugar (1.13). The value of
  most of them is too high as well. The whole warning, with the figures of the partners and of two Moroccan publications, stands on the pages of these cargoes (sugar apart, whose tables are
  USDA's), of Morocco and of its lanes; the pages of sugar, of its partners, of the passages and of the routes and the Route finder have a short one, the passages and the routes with their share
  counted once, and the CSV files of the lanes and of the passages a column `note`. The customs figures themselves are not changed.
- Routes C10_14 and C14 (since 30 December 2026): their pages gave 24 December 2026 as the end of the old Capesize average. They now give both dates, with the page of the publisher that
  reports a new one, 24 December 2027.
- Iron ore of Sweden for Germany, the Netherlands and Saudi Arabia (since 30 December 2026): the lane starts at Narvik, in Norway, the port of the mining company on the ocean,
  and no longer at Lulea, which serves the Baltic Sea. By sea to Germany: 3.1 million tonnes in 2024, where the page said 2.6. Sulphur of the United Arab Emirates leaves from
  Ruwais, where the trains of the gas fields bring it, and no longer from Jebel Ali; so do its urea and its ammonia, from the fertiliser terminal there.
- Fertilisers and sulphur from Russia for Romania, Bulgaria and Turkey (since 30 December 2026): the lanes start on the Black Sea, at Tuapse for the fertilisers and at Port Kavkaz for the sulphur, and no longer on the
  Baltic, at the other end of Europe. From Tuapse to Constanta: 470 nm, where the page said 4,560. The nitrogen solutions of Russia, whose port was not known, start at Saint Petersburg, or at
  Novorossiysk for the buyers on the Black Sea.
- Liquefied natural gas from the United States for Panama (since 30 December 2026): it lands near Colon, on the Atlantic side, where the country has its only terminal, and no longer crosses the canal.
- Red Sea (since 30 December 2026): the note "Drawn on the normal routing" is gone from the lanes that the map draws by the Cape of Good Hope, Saudi crude oil for the United States and
  the Netherlands among them. Where another port of the lane is reached through the Red Sea, the page says so.
- Costa Rica and Honduras (since 30 December 2026): the LPG that Costa Rica buys lands at Moín, on the Caribbean coast, and the iron ore of Honduras leaves from San Lorenzo, on the Pacific.
  Neither port was known, and both voyages were drawn through the Panama Canal.
- Ports that did not fit the trades of 2024, the year of the lanes (since 30 December 2026). The iron ore that China buys in India leaves from Paradip, where the page said Dhamra; the manganese of South Africa from Port Elizabeth,
  where it said Ngqura. The liquefied natural gas that Brazil buys in the United States lands at Salvador, where the page said Pecem, whose terminal closed at the end of 2023. The fuel that Ukraine buys by sea lands at Izmail, on the Danube,
  where the page said Odesa: the port takes ships of at most 7,000 deadweight tons. What Lithuania sells it goes overland. The zinc ore that Canada buys in Australia, Peru and Mexico lands at Vancouver, on the Pacific, where the page said
  Churchill, on Hudson Bay. The coke of Russia loads at Novorossiysk or, for China, at Vladivostok, where the page said Taman. The liquefied natural gas of Congo has its loading port, Pointe Noire, off which its floating plants are moored.
  Where no page read names the port of the year, the end now says "Port not known": the fuels of Libya, the zinc ore that Canada sells.
- Lanes kept for their history (since 30 December 2026): their page says that the ports are those of the trades of 2024, and that the cargo may have used another port in the years of the lane.
- Route finder (since 30 December 2026): for a trade that the map does not draw, the card says whether the port in the United States is the usual one for the cargo, a port whose page names the cargo in
  the other direction, or a general port; and what "May also cross" means where the trade can use other ports than those named.
- Coal (since 30 December 2026): the ports of the country pages, the pages of the passages, the routes of the map and the pages of the coal corridors say "Coal (all types)" where they said "Thermal coal",
  since their tonnage is of all coal. The lane of United States coal for South Korea says that Roberts Bank, where it loads, is in Canada.
- Moa Nickel, in Cuba (since 30 December 2026): its page says that the mine and the plant have been stopped since the end of June 2026, and gives what they made in 2025. It lists 4,000 tonnes of cobalt
  a year, where it said 4.
- Port pages of Los Angeles and Long Beach, New York and New Jersey, Hampton Roads and Rotterdam (since 30 December 2026): they list the largest lanes of all the ports of the place. The coal
  of the United States for India was missing at Hampton Roads. The pages of Lagos, Jakarta, Ras Lanuf, Roberts Bank and Maputo, which listed no lane, now have theirs.
  A page that lists five lanes says that they are the five largest: the port can have many more.
- Pages of commodities, lanes, passages, vessel classes, assets and events (since 30 December 2026): each opens at its top. When the page before it was of the same kind, it could open
  where the text of that page had been left, with its key figures out of sight.
- Pages opened from the keyboard (since 30 December 2026): after Enter or Space on a row of a page, an export of a country or an exporter of a commodity for example, the focus goes to
  the title of the page that opens, as it does after a result of the Search. It was lost when that page was of another kind.
- Steel from Italy to Germany is no longer drawn as a voyage of 2,513 nm around Europe: it goes overland.
- Iron ore from Brazil to Uruguay comes down the river on barges: its sea lane is gone.
- Country pages: the goods heading HS 8525 reads "Phones and transmission equipment", where it said "Transmission apparatus; television cameras".
- Oldendorff's fleet: about 780 ships in 2026, where the page gave the figure of January 2019.
- COFCO International stands under Switzerland, where it has its head office.
- Lanes: each port now shows the page of the end that it stands for, loading or discharge.
- On a phone, what the screen shows of the page of a commodity or of a passage no longer moves while the page loads.

## Release 22 (2026-12-29)

### Added
- Author: "Built by Nathan Couturier", with links to LinkedIn and GitHub, at the foot of the Controls panel, in the About
  window and on every static page.
- Owners of the mines, fields, refineries, terminals and pipelines: the year beside every name (the year of the page that
  gives it, or "read 2026" where the page carries no date), the share of each owner and the date a stake changed hands
  where the page gives them, and a line "To check" where a point could not be read.
- Voyage calculator: a list of the speeds that the Baltic Exchange gives for its standard vessel, each with its fuel a day
  laden and in ballast (four for the Capesize, from 14 to 11 knots, two for the Kamsarmax and for the Handysize), and a
  total commission in percent, taken off the freight. The vessel class pages list the same speeds.
- Price explorer: a "Full height" button on a computer.
- Map layers: with a commodity selected, a "Show all routes" switch.

### Changed
- Strait of Hormuz: the banner reads "traffic severely reduced", where it said "largely closed", and gives the oil flow
  estimated by the EIA (9.1 million barrels a day in the third quarter of 2026, 21.6 in the fourth quarter of 2025) before
  the number of ships. Every count of IMF PortWatch, for this passage and for the others, says that it is a count of the
  ships seen on AIS; many ships cross Hormuz with AIS off. The Red Sea and Black Sea banners say it too.
- Map, opening view: the largest seaborne lanes and the passages only. Freight routes come with a commodity,
  infrastructure with a commodity or a country, or from zoom 3. The names of the countries stand over the lanes.
- Map, with a commodity selected: only the freight routes that carry it or its group. A selected lane fades every other
  lane and route, two percentages never overlap (the larger share stays, the other comes with the zoom), and the marker of
  a passage is easier to touch.
- Price explorer: a taller plot, at least 240 pixels high on a laptop screen, with the units, the currency and the other
  switches behind one Options button and the sources and the rates behind an information icon.
- Voyage calculator: it opens at the speed of the route page, so that both give the same days at sea. C3, from Tubarao to
  Qingdao, opens at 11 knots, with 84.4 days at sea there and back and 2,194 t of fuel.

### Corrected
- Owners and operators that had changed: among the mines Hunter Valley Operations, Fording River, Elkview, Blackwater,
  Moatize, Trombetas, Hombre Muerto, Olaroz, Canadian Malartic, Cadia, Yanacocha, the Arlit mine of SOMAIR, Wodgina,
  Sorowako, Tabang, Black Thunder, Cerro Verde and Boké; among the refineries Priolo, Pulau Bukom, Negishi, Mizushima, Rabigh and
  Vadinar; and the operators of the Athabasca oil sands, of Priobskoye and of El Sharara.
- Capacity of three refineries, in thousand barrels a day: Pulau Bukom 237, Negishi 153, Mizushima 350.2.

## Release 21 (2026-12-23)

### Changed
- EIA daily spot prices (twelve series, among them Brent, WTI and Henry Hub): the weekly prices job asks the EIA's
  programmatic interface (api.eia.gov, version 2) for them, two requests a run, with a key registered with the EIA,
  instead of downloading twelve spreadsheet files from the EIA's web site, which has refused the update jobs since 22
  December 2026. The history on the site is kept; at each run the last 35 days are read again and the interface's values
  of those days are merged into it.
- Update jobs: a daily spot series that cannot be read, or that fails its checks, keeps the days it has; the run records
  how many series were refused and why, and still ends green.
- About > Sources: the licence text of the EIA's daily spot prices says how the series are read, quotes the EIA's API
  Terms of Service Agreement and says that what the atlas computes from them is its own arithmetic, not a figure of the
  EIA.
- The documents describe the new reader: the update guide and the README say what it asks, under which agreement the
  interface is read and that it is read with curl, under curl's own name, not through the atlas's downloader; the update
  guide also says where the key lives and what to do on a failure; NOTICE.md says what the agreement asks of the atlas;
  the methodology says how the daily series are now made.
- Publication: a deployment in progress is no longer cancelled by the next one, which waits for it; and what is built
  and published is the commit that the checks of the run ran on, not a newer one that has reached the branch meanwhile.
  The issue “Site not republished: a check failed” now says to start the deployment by hand, not to re-run the failed
  jobs.

### Corrected
- README and update guide: they say that a rebuild of the data from a fresh clone stops at the commodity pages, since no
  program downloads the EIA's international file any more.

### Removed
- No scheduled job asks the EIA's web site any more. The release watcher no longer asks for its pages on the oil transit
  chokepoints and on energy security (they are looked at by hand), and the monthly job no longer asks for the file of
  the international series: the pages keep the last file read, whose newest series date is 19 November 2026.

## Release 20 (2026-12-23)

### Added
- Proved reserves of oil and gas: the weekly freshness check also watches the two lists that are read by hand, and opens
  an issue once they were read more than 396 days ago.

### Changed
- Before a publication, the data validator refuses an emptied reserves, capacity or products table, and a world total
  whose source is not registered.
- The browser check of sources and years also opens the Natural gas, LNG, Uranium and Aluminium pages and Canada's
  country page (201 pages in all), and measures the gap between the figures of the products table.
- FAOSTAT and the pages of the World Nuclear Association are read again at the next monthly run while their record
  carries a failure, rather than only once 80 days have passed.
- The documents and the project record name the owner of the atlas, and a visitor, without a pronoun, and a test keeps
  them so; the summary of the sanctions event of 6 April 2018 repeats a name where it used a pronoun.

### Corrected
- Texts of five vessel pages (the very large and mid-size gas carriers, the chemical and handy tankers, the
  Newcastlemax), of the Simandou route and of its event, which followed the wording of a page, are restated in the
  atlas's own words. No figure changed.
- Vessel class pages: the line under “Size range” says which end of the band is the atlas's own (the Newcastlemax band
  as a whole; the lower end for the Capesize and the LNG carrier; the upper end for the VLGC), where it credited a
  publisher for it. The bands are unchanged.
- LNG capacity: in the tables of the LNG page, a country total that leaves out units with no capacity figure is marked
  “≥” (the count of these units stays in the row's note, in the CSV and on the country page); the notes of the two
  construction tables name the countries that have no row and count the units by final investment decision status.
- LNG capacity on country pages: the two liquefaction lines, and the two regasification lines, stand together, the
  operating one first; the operating lines of Qatar and Russia name the plants that the atlas's map marks as damaged or
  suspended, and the lines under construction name the units that GEM marks Pre-FID.
- Refined products: the sentence under Products by country says that its six products are built from seven EIA series,
  where it spoke of seven product series; Germany's jet fuel and kerosene figure says, in the mouse-over of the cell and
  in the CSV file, that it is jet fuel alone; naphtha is in neither the clean nor the dirty group, and the page says
  that EIA has no series for it.
- Apparent consumption of alumina, copper, aluminium and steel: the world total is no longer rounded to two digits
  (alumina 142 Mt, not 140; steel 1,820 Mt, not 1,800) and says whether it is USGS's world total or the atlas's sum of
  USGS's lines; the World row of the CSV file carries the same figure under USGS's name, no longer rounded to two digits
  or marked as an Atlas estimate; the notes under steel and alumina now call the figure the sum of USGS's lines, where
  they gave it as USGS's world production, and the note under steel gives USGS's own 1,880 Mt.
- Concentration blocks of Metallurgical coal, Potash and Refined products: rows that carried the name of another row are
  told apart, and Potash's two production rows name their basis.
- A key-figure tile whose note is opened takes the whole row and is scrolled into view, where it became a tall, narrow
  column.
- About > Sources gives the year of the data of five more sources of gas figures.
- The IMF's four monthly price series say the day they were fetched and, once late, that they have not been fetched
  again since that day; the register of sources no longer says that a person saved the answers.
- “Tianjin” on routes that carry no LNG opens the port of Tianjin, not an LNG terminal; the port of Lagos lists the
  routes that name Apapa, and the port of Samarinda those that name Samarinda, Kalimantan; on the LNG route from Western
  Australia, “Jurong” opens the Jurong Island LNG terminal.
- Update jobs: when the data checks refuse an update, the log of the run and the issue give what the failed checks
  printed.
- Update jobs: an update dropped as a whole, refused by the data checks or not pushed, no longer counts towards “Data
  update failing”, “Check failing” or staleness for the sources of that run.
- Update jobs: a partial reading of the customs data, European or of the United States, stays one failure and records
  the latest month that the site holds; the European one also says how many codes were read; About > New data dates a
  customs source whose entry carries a failure by its last attempt.

## Release 19 (2026-12-20)

### Added
- 83 more ports have a page of their own: the ports that the freight lanes name, that carry at least 10 Mt of the lanes'
  tonnage and that the IMF PortWatch table places within 15 km of the point that the lanes use for the port (13 ports of
  that size have no page: 12 are held back, each for a stated reason, and Gibraltar, which is not in the atlas's list of
  countries, is left undecided). Each page shows the commodities and the lanes that name the port and, for 72 of them, a
  block of the World Port Index; search finds them, and the end of a route at one of them links to its page (an LNG
  route keeps the LNG terminal where its end names one, as at Qalhat; on 16 routes that carry no LNG the end named
  Tianjin still opens the page of an LNG terminal, Tianjin LNG, and not the new port page). Six names that the lanes use
  (Hampton Roads, Tanjung Priok, Newark, Ras Lanuf, Apapa and Europoort) now open the page of the port that carries
  their code. The share of the lanes' tonnage that ends at a port with a page goes from 72.94% to 94.12%, and the
  countries with a port page from 55 to 83 of the 146 that have a lane. These ports have no figure of output or
  capacity, no limits of their own and no weekly traffic series; their pages read "Status not stated".
- The Panama Canal and Suez Canal pages have a block "Official notices": 4 dated notices for Panama and 2 for Suez, each
  of two sentences about a page of the canal's own authority, with the page's address and the date it carries (or the
  month it was read). The atlas states facts in its own words, copies no text and shows no lake level and no toll.
- The quarterly flows of oil and LNG through passages, from the EIA's Global Energy Security Data of 16 November 2026,
  now cover eight passages: the Strait of Malacca, the Danish Straits, the Turkish Straits (on the Bosphorus page) and
  the Panama Canal join Hormuz, Suez, the Bab el-Mandeb and the Cape of Good Hope. The new entries (the oil of these
  four passages and every LNG entry) give the third quarter of 2026 beside the same quarter of the year before; the oil
  entries that Hormuz, Suez, the Bab el-Mandeb and the Cape already showed keep their quarters (the third quarter of
  2026 beside the second, and the fourth quarter of 2025 for Hormuz). The Bab el-Mandeb has no LNG entry, because the
  EIA's cells for it are dashes in the third quarters of 2026 and of 2025, and the atlas never reads a dash as zero.
- The "Calendar years" lines of the passage pages have a second line by ship type (tankers, dry bulk, containers and
  other), from IMF PortWatch's yearly volumes.
- The lane pages of the United States and its country page show where the cargo left: a block "Customs districts of
  export" on the lane page (the five largest districts, then the others, with what a share is a share of and the year)
  and a line "Districts" under "Load", in the folded section "Freight" of the country page, which names the five largest
  districts and the basis of its shares. The shares are the atlas's own estimates from the Census Bureau's export file
  of December 2024 (corn, soybeans, wheat, sorghum, soybean meal, rice, cotton, ferrous scrap, refined products and LPG,
  by vessel shipping weight), from the EIA's coal file by district (coal) and from the Census Bureau's crude oil
  quantity in barrels by district (crude oil, all destinations). A customs district groups several ports, and the lane
  is still drawn through its gateway port.
- The two coal pages have new folded blocks, three on both and a fourth on the Thermal coal page: coal exports by type,
  thermal and metallurgical side by side for the 14 largest exporters (2025); thermal and metallurgical coal by pair of
  countries, in 3 groups that are never added (the table of Australia's Department of Industry, Science and Resources,
  United States exports as declared, Queensland producers' sales); coal exported by port, in 2 groups (Queensland ports
  and United States customs districts); and, on the Thermal coal page, production by rank for 10 countries, with a line
  under it on the two grades whose prices the atlas quotes (Newcastle and Richards Bay, World Bank Pink Sheet, 2026).
- The copper, lead and zinc pages show 7 figures of the study groups' press releases (the ICSG's of 23 November 2026 for
  copper, marked preliminary; the ILZSG's forecasts of 19 October 2026 for lead and zinc, marked forecast), each with
  its period and its release date, in a folded block that disappears when its release is older than 75 days (copper) or
  200 days (lead and zinc). A ratio of refined to mine lead supply (3.1) is computed from the two forecasts. No file of
  these figures is offered.
- Three USGS tables that were on disk and that no page showed are now built: primary aluminium smelter capacity at
  year-end (12 countries, 2025), ferrosilicon production (13 countries, 2025), and the blocks of the United States for
  molybdenum and natural graphite (apparent consumption, and the net import reliance of graphite). The aluminium page
  has a folded block "Output against capacity" for the 12 countries that both USGS tables list, with a world line of
  93%.
- The bauxite and alumina page has the apparent consumption of alumina by country as an estimate of the atlas (12
  countries in 2024, with their shares of the world; the table's source line prints that world as 140 Mt and its note
  gives the USGS's figure, 142 Mt of alumina), and "Consumption" is a choice of "Colour countries by" for the page.
- The platinum-group page has two tables of mine production in 2025, platinum and palladium, from the USGS Mineral
  Commodity Summaries (their world lines, 168.7 t and 194.1 t, are the sums of the USGS's lines, and their notes give
  the USGS's rounded world totals, 170 t and 190 t), and a second year in the table of the metals together, with the
  line that the USGS publishes for the producers it does not name.
- The pages of wheat, corn, soybeans and sorghum have a folded block "US export inspections": the cumulative weekly
  inspections of the marketing year against the year before, the average of the complete years before it (five at most)
  and the USDA's forecast or estimate of the year's exports, and the share of each calendar month. The Quality tab has a
  twelfth column, "Pace", for the block. The weeks come from the Federal Grain Inspection Service's yearly files, summed
  by the atlas, up to the week that ended on 3 December 2026. They are inspections, not sales and not customs exports.

### Changed
- The transit figure of the Panama Canal page is the Authority's fiscal year 2026 count (13,951 transits, against 13,404
  the year before), with its tonnage in the Authority's own unit, 521 million PC/UMS tons, not converted. The note of
  the figure no longer gives the count of transits by set of locks (Neopanamax and Panamax), which it gave for the year
  before.
- On the lane pages of the United States that show the customs districts, the sentence that said that no source splits
  the trade between ports is replaced by one that says that the split is a statistic of the whole country's exports, not
  of the lane's cargo; the lanes that have no such block (LNG among them) keep the earlier sentence.
- The notes of the Crude oil page changed: the Malaysia note quotes the cause that the EIA states for the gap between
  customs data and production; the Iran note cites the EIA's own estimates of Iran's exports beside the customs figures;
  the importers table notes Panama's imports against its oil demand; the United States exports row gives the share by
  customs district. The CSV file of the exporters table no longer carries the Iran warning, so that the EIA's estimates
  of Iran's exports are in no cell of the file: a short warning, which names no country and sends to the notes of the
  commodity page, stands in the note of its total row. The same notes changed where the atlas repeats them: on the
  country pages of Iran, Malaysia, Panama and the United States, on the lane pages that carry the Malaysia warning and
  in the Route finder, which prints the Iran and the Malaysia warnings.
- The notes of the pages of rare earths, tin, silver, zinc, lead and manganese now name the countries that the USGS
  marks "NA" (not available), in words that differ from those of a figure marked "W" (withheld); the notes of bauxite,
  graphite, lithium and potash already named the withheld figures, and the note of the ferro-alloys page now names one.
  The note of the ferro-alloys page no longer says that it has no production table.
- The weekly update of the prices reads the US grain export inspections in a step of its own; the Data freshness tab
  gets a family "Season and climate" for them when the site is next published after the first run of the step on the
  published code (a run that changes nothing but the status files does not publish the site again).
- The update guide has a section for each source or table that this release reads or builds: the USGS Mineral Commodity
  Summaries, the study groups' figures, the notices of the passage pages, the United States customs districts, the ports
  of the lanes, coal by type, by port and by rank, and the weekly grain inspections, each with the commands to run and
  what to check afterwards. The data checks read the new files (the study groups' figures, the coal blocks, the pace
  files, the notices and the district file), and the guard that compares a rebuild with the last commit refuses a pace
  file whose weeks got shorter or whose last week went back.
- METHODOLOGY.md has two new sections, "The season: pace, climate, rivers and what they are not" (23) and "Passages and
  risks at sea" (24), and four new subsections ("Ports of loading and discharge from official statistics", "United
  States crude, by customs district", "Coal by type, by port and by rank" and "US export inspections"); NOTICE.md
  credits the new sources.
- The Sources list of the About window has 79 entries: five were added (the ICSG, the ILZSG, the USDA's inspections, and
  the pages of the Panama Canal Authority and the Suez Canal Authority). The entry of the Census Bureau's export file in
  that list now says that the site prints totals of the file by product, country and customs district (for LPG the
  quantity and the weight by vessel; for crude petroleum the quantity in barrels). Three other entries of that list
  changed: the entry of the Panama Canal Authority's results is now named after the news release of 21 October 2026 and
  links to it; the entry of the EIA's country analyses says that the EIA's estimates of Iran's exports are quoted
  singly, with their date, and that the atlas offers no table or file of them; and the entry of the EIA's Global Energy
  Security Data quotes the source line of its Tables 3 to 10.

### Corrected
- The monthly update of 16 December 2026 was discarded whole by the data checks, and the site kept the figures it had.
  The December edition of the USDA's Production, Supply and Distribution file sets Ethiopia's corn exports of 2026/27 to
  zero; the row left the exports of Ethiopia's country page with its history of 22 years, and the check that compares
  the files before and after an update read the lost history as a table that had lost more than a tenth of its rows. The
  check now counts the histories inside the rows of the country pages over all those pages together, and the rows
  themselves page by page as before; every other file is checked as before. The USDA's newer figures are expected to
  reach the site with the next monthly update (scheduled for 15 January 2027, or a run started by hand before it):
  rebuilt offline, the December file passes the corrected checks.
- The About window's "What changed" and its feed could not be rebuilt by an update that brings new data of a source that
  is dated by a year alone (the USDA file, the USGS Mineral Commodity Summaries): the sentence that dates the new data
  stopped on the year. It now says "the 2026 edition" for the USGS summaries and "new release" for the USDA file.
- The Data freshness tab and the weekly check called a monthly series that the weekly job reads (the World Bank's Pink
  Sheet, the indicators of the BLS, of the Dallas Fed and of the New York Fed, the ECB's monthly rates) late from the
  15th of the second month after its latest month. A month that its publisher posts around the 15th reaches the site
  only with the next weekly reading: on 15 December 2026 the check opened two issues "Data stale", for the BLS and the
  Dallas Fed, whose November figures were read on 17 December. In the Data freshness tab and in the weekly check such a
  series is now late from the 25th. The Price board keeps its own mark: there a monthly series is marked late from the
  15th, which says that the atlas holds no newer value yet.
- The Guide's lists of units left out mb/d (million barrels a day), which the passage pages already printed. It is in
  the lists now, with the two that this release brings: bcf/d (billion cubic feet a day) on the passage pages and the
  word "alumina" after a unit ("Mt alumina", on the bauxite and alumina page); the list that holds the word is now
  headed "Symbols and words".
- NOTICE.md and METHODOLOGY.md said of several sources that no text of their pages is copied, or that no row or copy of
  their files is kept. That was true of what the site shows and serves, not of the files that the tests read
  (`pipeline/tests/fixtures/`), which keep short passages of the cited pages, word for word, and cuts of a few
  publishers' files, the rows of the grain inspection files among them. NOTICE.md now has an entry that says what these
  files hold and that each keeps its publisher's terms, the sentences concerned say what the tests keep, and a test
  holds the entry to the folder. No page shows these files. NOTICE.md also says what is shown of the words of a press
  article and of Wilhelmsen's page: two statements of the vessel pages on gas carriers follow that page's wording
  closely (a known limit in PROGRESS.md). Of what a page shows, two sentences of the list of sources change: the licence
  of the Panama Canal Authority's release of 14 June 2021 says that the title of the release is the name of its entry,
  and the licence of the monthly Census files that the concordance file kept with the records of the tests is a cut.

## Release 18 (2026-12-08)

### Added
- The Crude oil and Natural gas pages have a table of proved reserves by country, a key figure "World reserves" and a
  "Reserves" choice in "Colour countries by" that colours the map by the table, each figure with its source and its
  year. There is no download of these two tables.
- The oil table has 42 countries, 2024, in billion barrels (Gbbl), from the column of OPEC's Annual Statistical Bulletin
  2025 as Wikipedia's list of proven oil reserves gives it. That column leaves out oil sands. Canada is therefore not in
  the table, is not coloured and has no crude oil reserves line on its country page. The world figure (1,566.9 Gbbl) is
  the column's own line and leaves oil sands out too; the row "Not given by country" holds the rest of that line, among
  it the figure that the column gives for Canada.
- The gas table has 101 countries, 2021, in billion cubic metres (bcm), from the column headed "U.S. EIA (2021)" of
  Wikipedia's list of natural gas proven reserves. Its world figure is the sum of the rows, not a published total.
- The country pages show each country's proved reserves of oil and gas with its share of the world total (102 pages)
  and, in the section "Capacity, share of world", its LNG capacity with its share and its rank (72 pages). The source
  line of that section names Global Energy Monitor and says that the data are adapted.
- The LNG page has four folded tables of capacity by country, in million tonnes a year (Mtpa), from Global Energy
  Monitor's Global Gas Infrastructure Tracker, October 2026 release (CC BY 4.0; the atlas sums the unit rows of the
  workbook by country and says so): liquefaction 527.43 Mtpa in operation in 24 countries and 265.49 Mtpa under
  construction in 14; regasification 1,198.32 Mtpa in operation in 50 countries and 222.35 Mtpa under construction in
  21. The notes say that a capacity is not output or exports, that a country's sum is a floor where the workbook gives
  no capacity for some of its units, and which assets the atlas's own layer records as damaged or suspended although the
  workbook lists their country's units as operating. The page's note says that customs tonnage is 91% of the 406 Mt that
  GIIGNL gives for 2024.
- The Refined products page has a folded table "Products by country": the demand for motor gasoline, jet fuel and
  kerosene, gas oil and diesel, fuel oil, LPG and other products, and the total, in thousand barrels a day (kb/d), for
  the 25 largest consumers and the world in 2025, from the EIA's International Energy Data. Each row also shows the
  share of clean products against fuel oil: gasoline, jet fuel and kerosene, and gas oil and diesel as a share of those
  and fuel oil. LPG, other products and naphtha (the EIA has no series for it) are not in it. The grouping is the
  atlas's own and the text under the table says what the share is against.
- The table of products has a CSV file with the product figures and the total of each row, their source and licence.
- The Guide explains the two new units, Gbbl (billion barrels) and Mtpa (million tonnes a year).

### Changed
- The notes of the Crude oil and Natural gas pages say where the reserves table comes from. The notes of the Refined
  products page say that the product series add up to total oil demand, where they said that four products do not, and
  that the lanes of the page are one customs commodity, HS 2710, and do not say whether a lane carries gasoline, diesel
  or fuel oil. The note of the LNG page adds that its capacity tables are nameplate capacity and not output.
- The paragraph of the About window on Wikipedia lists the proved reserves of oil and gas among the figures credited to
  it, and the Sources tab lists the three new sources.
- The update guide describes the yearly reading of the two reserves lists and the reading of a newer Global Energy
  Monitor workbook, with the commands to run after each.
- The size budget of the scripts of the site is raised from 700 kB to 800 kB, for the energy pages that follow.

### Corrected
- The notes of the LNG page said that country pages show no world rank for LNG, which the new capacity lines make
  untrue. The notes now say that country pages show no world rank for LNG trade and that their capacity lines show one.
- The update guide gave the command that writes the table of sources, in its section on the World Port Index, without
  the interpreter that runs it.
- The Guide's lists of units left out two that pages already used: GW (gigawatts), in a table of the Uranium page, and
  Fe (iron), in "Mt Fe" on the Iron ore page. Both are now in the lists.

## Release 17 (2026-12-04)

### Changed
- The site has one light style, Nautical: a pale sea, a cream land, navy text, the titles and the figures in a serif. It
  replaces the dark style; there is no switch between the two. The layout, the figures, the texts and the behaviour of
  the site are unchanged.
- On the map, a line is drawn opaque with a white edge, so that two crossing colours stay apart on the sea and on the
  land, and the moving dots are dark beads on the lines. The selected lane, route or pipeline has a navy edge. The
  icons of the assets are navy discs with a ring that tells their family or their status. Country names over a
  colouring are navy with a white halo, and the colouring itself is an opaque ramp from a pale tint to the colour of
  the family.
- The colours of the commodity families are a little darker than before, so that every line reaches a contrast of 3:1
  on the pale sea and on the land. Where one of these colours is set as text, a darker variant reaches 4.5:1 on the
  panels.
- Panels and windows are opaque cream cards: nothing behind them shows through, and nothing glows. A pressed chip is
  navy with white text.
- The share image, the icons, the page for a missing address and the static pages follow the same style.

### Added
- Source Serif 4, a serif typeface under the SIL Open Font License 1.1, for the titles and the figures. The site serves
  it itself, as it serves Inter Tight.

### Removed
- The dark style, and IBM Plex Mono, the typeface of the figures until now.

## Release 16 (2026-12-04)

### Corrected
- The Data freshness tab calls the two customs sources that are read every month late from the 18th, a day later than
  before: the 18th of the fourth month after its latest month for Eurostat, of the third for the US Census Bureau. The
  monthly reading is set for the evening of the 15th, and GitHub has started scheduled jobs up to 24 hours 53 minutes
  after their set times: with the 17th, a row could have said "A newer month should have been published by now." while
  the month was still being read.
- Rows with equal quantities keep one order, whatever machine builds the pages. In the main flows, in the ranked tables
  of exporters and importers built from the customs data of CEPII BACI, and in the fine-metal totals, rows whose
  quantities are exactly equal stand by the value that customs declare for them, the larger first, then by the country
  codes. Rows that only print the same rounded figure keep the order of their unrounded quantities. The other ranked
  tables are ranked without a declared value (those from USDA, the EIA, the USGS, FAOSTAT and the other sources that
  are not customs data, the atlas's own estimates of consumption, and two kinds of customs tables: those of the member
  states of the European Union and the tube exporters of the steel page): for equal figures they keep the order in
  which they are read, as before. On the page of the platinum-group metals, the last of the twenty main flows had
  changed on 4 December 2026 with the machine that built the page (three flows stand at 13 t, and two of them close
  the list). The page keeps the twenty flows it shows since that day, and two pairs of equal flows change places: South
  Africa to Hong Kong now stands before the United Kingdom to North Macedonia (33 t each), and Belgium to Germany
  before Russia to Hong Kong (20 t each). Countries with equal figures change places far down the ranked tables of the
  copper, silver, tin and urea pages, and the rank that fourteen country pages give for those figures moves by one or
  two places. Lanes, port pairs and the pairs listed under a passage change places where their tonnages are equal. No
  quantity and no value changes.
- "What changed" in the About window no longer lists under "New data" a source that the atlas reads for the first time.
  On 4 December 2026 it listed Eurostat and the US Census Bureau, though neither had published a new month. A source is
  listed from the first change that follows its first reading; the entry of that day stays as it was written.

## Release 15 (2026-12-04)

### Added
- Lane pages have a block "Latest months", directly under the tiles. It charts what the reporting country declared in
  its customs statistics, month by month to its own latest month: the importing member state of the European Union or
  the Union as a bloc (Eurostat Comext), the United States as exporter or as importer (the US Census Bureau) or India as
  importer (UN Comtrade, read by hand). Under the chart it gives the last twelve months, the base year as the same
  reporter declared it, and the change of the first against the second. A lane that two countries declare has one chart,
  a line for the importer and a dashed line for the exporter. The block is shown beside the yearly CEPII BACI figure and is
  never added to it. On 3 December 2026 the files held 53 groups, with a latest month of September 2026 (August 2026 for
  India).
- Commodity pages have a closed fold "Latest months, as declared": for each customs group of the page, a table of the
  largest partners of the reporter with a line of the last two years, the last twelve months, the base year as declared
  and the change, a chip for each reporter where a group has several, and a line saying what share of the group's yearly
  flows the table speaks for. A phone's width leaves out the base-year column. The table of the European Union lists an
  origin only when the Union imported at least 1,000 tonnes from it over the period read; the sums and the lane pages
  count every origin. A table whose figures are estimates is headed "2024, same source" where the tables of declared
  figures read "2024 as declared".
- A figure of these blocks is the sum of the months that have a record. When a month of the twelve has none, the cell says
  how many have one ("9 of 12 months to Sep 2026"); a window with no month reads "none recorded", never a zero, and a
  figure in thousand tonnes that is not zero is never printed as zero (a sum under 0.05 kt keeps two significant digits,
  "0.025 kt"). The months with no quantity recorded are listed under the chart. When the file of a group cannot be loaded,
  the block says "The latest months could not be loaded."; a group with no file prints nothing.
- The blocks say whether a figure was declared or estimated. The United States' monthly exports of crude oil and of LNG are
  "Atlas estimate", converted by the atlas from the barrels and cubic metres the Census Bureau gives (crude oil at 7.33
  barrels per tonne, which the note names as the atlas's median, over 1980 to 1999, of the ratio of two EIA series of the
  United States' crude oil production; LNG at the density of the Bureau's own vessel rows of the month), with two
  significant digits; the change of two estimates is printed with two significant digits too. The United States' exports
  are domestic exports; goods of foreign origin shipped out again are not counted, and for crude oil, direct reduced iron,
  monoammonium phosphate and potash, the groups in which they are at least 1 % of the Bureau's exports of 2024, a sentence
  under the figures says so and gives the two totals: "Not counted here: the exports of goods of foreign origin shipped out
  again, which the Census Bureau records apart. For potash they were 4.33 Mt in 2024, to all destinations, against 0.10 Mt
  of domestic exports." A share of India's net weights is an estimate that UN Comtrade makes: a dagger beside the partner
  in the table and a line on the lane page give it.
- Where the base-year figure as declared lies outside the usual range around the CEPII BACI figure of the pair, the lane
  page gives the ratio, with two decimals, and the BACI figure and says that the atlas does not establish why; the table
  marks the row with a double dagger and one footnote.
- The Guide has three entries for the two blocks and their country-name buttons, and the chart that two countries declare
  has a text for a screen reader for each declaration ("Declared by Germany:"). Each chart of the latest months has a table
  of its points for a screen reader, with a note for a month with no quantity or one that is an estimate.
- The Guide's entry of the commodity table says the rule of the table of the Union (“The table of the bloc lists at most twelve
  origins, the largest of the Last 12 months among those whose imports reach 1 kt over the months of the file.”), the line on
  goods of foreign origin shipped out again and the sentence that a failed load prints (“When the latest months of a group
  cannot be loaded, the block says so and the other groups are still printed.”).
- The Sources tab of the About window names Eurostat (with its notice that it is not responsible for the figures as
  converted and summed by the atlas), the US Census Bureau (cited as the source of the original data only) and UN Comtrade
  ("Source: UN Comtrade.") for the latest months of trade.
- The Data freshness tab has a family "Latest months of trade, as declared" with a row for each of the two customs sources
  read every month (Eurostat and the US Census Bureau); the rows are dated once the monthly job has run, a source is
  called late from the 17th of the fourth month after its latest month for Eurostat and of the third for the Census Bureau,
  and the publication calendar names the monthly job.

### Changed
- The About window's list of limits says that the yearly flows are customs data of 2024, published a year or more after the
  fact, and that the blocks of the latest months are the monthly statistics of single reporters, about two months old when
  they are published. The freshness lead-in says that the monthly customs statistics are read every month.
- The Method tab of the About window says how a sum, a count of months and a change are made in the two blocks.

### Corrected
- The port of Pengerang, Malaysia, had the code of Penang in the freight engine; it has its own code (MYPGG, the one of IMF
  PortWatch's ports table) in the lane, pair, port and zone files and the port asset, and MYPEN is Penang again. Only the
  code changes: the 27 pairs of crude oil into Malaysia that went through it.
- The name of São Tomé and Príncipe carries its accent on the map and in the search.
- The About window no longer says that trade statistics are annual.

## Release 14 (2026-12-03)

### Added
- The price explorer has a "Log scale" switch (it is not available for a chart that holds a value at or below zero)
  and a "12-month average" switch that draws a dashed line in the colour of each series. Each vertical axis carries
  the unit of its series ("index (start = 100)" when the lines are indexed), and the "Index to 100" line gives the
  base date or dates.
- The price explorer has a "Units" button after "CSV". For 54 series it offers the unit of their market next to the
  published one (pounds, bushels, grams, barrels, tonnes, megawatt hours, US cents per pound), with the sentence of
  the factor, its source and its kind (a definition, a convention or an assumption); the two conversions of crude oil
  and propane to tonnes are labelled "Atlas conversion, assumption". For 54 monthly series in dollars it offers a
  currency (euro, yuan, yen, rupee, Australian dollar or real) at the European Central Bank's monthly average rates,
  with the ECB cited, the modification stated on each converted line and the month's rate in the readout. The CSV
  stays as published and says so. The unit and the currency are in the address.
- The statistics of a single series have a "Volatility" tile (the standard deviation of the log returns of the visible
  window, as a percent a year), and a closed fold "Seasonal pattern" in the side column draws the index of each
  calendar month against the year's level, and says why it has nothing for an annual series, a deviation series, a
  series with a month at or below zero near the window, a window under three years or a calendar month with too few
  values.
- Four monthly series of the IMF: uranium (the Nuexco restricted price), cobalt, palladium and molybdenum (LME spot
  prices), from January 1992 to October 2026 (molybdenum from May 2010), credited to the IMF, with no download.
  Uranium has a price on its page for the first time; the cobalt and molybdenum pages open on these series; the four
  are marked "late" from 15 December 2026 until a newer reading is added.
- Four more daily prices of the EIA join the refined products: gasoline and ultra-low sulphur diesel at the US Gulf
  Coast, reformulated gasoline and CARB diesel at Los Angeles, with the credit "EIA (source: Refinitiv)" and no
  download.
- Steel has a value: the USGS's annual index of steel mill products (2021 to 2025; its table calls it a "producer
  price index"), labelled "not a price in dollars". Metallurgical coal has a value: the EIA's annual export unit value
  (2000 to 2025, the last year estimated), with the EIA's own definition quoted, labelled "not a market price".
- The explorer says where a price is quoted ("Quoted at Cushing") under what the series measures, with a link to the
  asset page, for 11 series: WTI, Mont Belvieu propane, the New York Harbor products, Australian and South African
  thermal coal and four Rotterdam prices.
- The price board has eight more rows and the weekly "What changed" digest and its feed can name the new series when
  they move.
- The Guide describes the price explorer: its chips and date lookup, statistics, switches, the Units window with units
  and currencies, the price board, the CSV, where a price is quoted, a series marked late, and the units of a price
  (barrel, bushel, megawatt hour and the others). The price chart has a name for a screen reader that says its series,
  units and currency, and whether the lines are indexed, real or on a log scale or carry the average.
- The Sources tab credits the European Central Bank for the exchange rates and has an item for the IMF's monthly
  series and one for the metallurgical coal series. Once the weekly job has read the ECB's rates, the Data freshness
  tab lists them.
- The notes under "Price history" of the uranium, cobalt, steel and metallurgical coal pages say what each figure is.

### Changed
- Prices are printed with the decimals their source publishes (aluminium 3,061, not 3,061.00; propane 1.019, not 1.02;
  sugar 0.43, not 0.430) in the price explorer, the price board, the event pages and Freight market now; a negative
  price uses a true minus sign. A monthly series whose source drops trailing zeros shows the largest count of decimals
  of its file, and the IMF's four series and the two deviation indices are printed by magnitude.
- The key figure of a commodity page and the price explorer say what a value is. The USGS's import and mine unit
  values of bauxite, alumina, graphite and sulphur read "Annual value" and "not a market price" in place of "annual
  average"; an index reads "not a price in dollars". The explorer's block reads "What the series measures" when a
  charted series is a unit value or an index. The notes of the sulphur and graphite pages call the USGS figures
  "values" and not "prices".
- The "Price history" notes of the platinum-group metals, molybdenum and sulphur pages name the series the page now
  holds: the IMF's monthly palladium and molybdenum, the USGS's annual rhodium, and sulphur as an annual unit value. The
  note of the molybdenum page also says that it has two prices, the IMF's monthly one and the USGS's annual one.
- The note of the platinum-group metals page says that the flows are valued at the platinum price only; palladium,
  rhodium and the other metals have prices of their own that the valuation does not use.
- A price series chosen with Enter in the Search, and a row of the price board chosen with Enter, take the focus to
  the price explorer.
- At a deep zoom the price axis labels each tick with its own value (13.5k, 14k, 14.5k where it read 14k, 14k, 15k).
- Other sentences of the price explorer and the price board that told the visitor what to do ("Show statistics for
  this series", "Look up a date", "Rebase every series" and others) are statements.
- The About window says that the weekly job reads the daily and monthly price series except the IMF's, which are read
  by hand, in place of "Price series are daily or monthly and are checked every week".

### Corrected
- The chart of Thai 25% rice drew a price of zero for March to June 2008, months for which the World Bank's workbook
  gives no quotation. Those four months are shown as no value, like February 2008 and the three other months for which
  the sheet gives none (August 1988, June 1989, June 1990); the series' basis names the eight months, and the Low tile
  of a window that holds them no longer reads zero.
- A monthly series was joined by a straight line across a month with no value; it is drawn with a gap, as a daily
  series is over more than seven days (Thai 25% rice, Vietnamese 5% rice, sunflower oil).
- One Escape closed the page and the price explorer together when both came from the address; it closes one of them.
- Three sentences of the price explorer told the visitor what to do ("Use "Add series" to chart another commodity.",
  "Not a date. Try 2008, Q3 2008, Mar 2008 or 14 Mar 2008", "Hover the chart, or type a year ... to read the exact
  value."); they are statements.
- The title of the port links of the route pages said "Open the asset page of ..."; it says "Opens the asset page of
  ...".
- When a price series cannot be loaded, the explorer says "The price series could not be loaded." and prints no file
  name.

## Release 13 (2026-12-02)

### Added
- For a visitor who uses a screen reader or only the keyboard: every chart that draws a series (the annual volume of a
  lane or a route, the weekly traffic of a passage or a port) has a short text that says what it shows over the window
  displayed (the number of values, the first and last date, the latest, the lowest and the highest value, how many are
  Atlas estimates); the annual chart of a lane or a route page has a table of its years; the map says what it draws,
  and the passage markers say the figure of their hover card; a spoken line says what a choice did (a vessel class, a
  country isolated or released, the colouring, a commodity, a family, a page opened without the keyboard; it speaks
  after a key, a press, a click that came without either, and a move back or forward in the history, it waits up
  to ten seconds for the title of a page on a slow connection, and where it counts the lanes and the flows drawn it
  gives the counts only when it knows them all). None of these texts is shown on the screen. One sentence in "Known limits" of the About window says that the lanes, routes,
  assets and country fills of the map cannot be reached one by one, and that the same lists are on the pages.
- Pages that a search engine can read: one page for each commodity (51), for 13 of the 30 passages, for 18 of the 20
  vessel classes, for each of the 301 freight routes, for 43 of the 80 events and for 223 of the 239 countries, and a
  list of the routes, of the events and of the countries. Each shows its figures with their publisher and year, the
  licence of its sources and a link that opens the same page in the atlas; a passage page prints the sources of its
  summary under it; a note or a warning under a figure is printed clause by clause, and where a clause cites a figure
  of another publisher that the pages do not print, the note says so ("One clause of this note cites a figure of another
  publisher and is not reprinted here."); a sitemap lists them. Figures of the USDA,
  of IMF PortWatch and of the Baltic Exchange, and the distance and the laden days of a route, are not printed on
  them.
- The static pages and the Sources tab of the About window give the citation that the terms of a publisher ask for: the
  closing line of a page that uses the FAO's FAOSTAT data ends with a sentence of its own, for example "FAO. 2025.
  FAOSTAT: Crops and livestock products. Accessed on 22 November 2026. https://www.fao.org/faostat/en/data/QCL Licence:
  CC-BY-4.0."; a page that uses CEPII's BACI data lists "CEPII, BACI, version 202601, last update 30 January 2026
  (Etalab Open Licence 2.0)" among its sources; a page that uses the EIA's chokepoints data carries the sentence
  "Source: U.S. Energy Information Administration (Mar 2026)."; the Sources tab prints the same text as "Citation: ..."
  under the licence of each of these entries, and of the EIA's coal file ("(Oct 2026)").
- For a visitor who runs no script, the first screen of the document says what the atlas is and links to those pages.
- The About window opens on "What the atlas is": the atlas as an interactive map of the world's raw-material trade and
  of the freight that moves it, a line of counts (commodities, freight routes, vessel classes, chokepoints and
  infrastructure assets, as of the release), and where the freight is (under "Routes by vessel class" in the Controls,
  and in the Route finder). "What it does not do" gains a fourth line: the atlas prints no freight rate per tonne or per
  day. The release line and "What changed" come after it.
- A Guide, the second tab of the About window, reached from the About button and from a button in the About tab: nine
  sections that describe the screen, the Controls, the legend, the units (what t, kt, Mt, kb/d, bcm, tU and the symbols
  Cu, Ni, K2O and the others stand for), the map, the pages, Prices and History, the phone and the tablet, and the
  keyboard (what Escape closes and in which order, the keys of the Search, of the About window, of the Year slider and
  of the map, the Tab order, where the focus goes when a page opens). It says that the map can be rotated and tilted
  with Shift and the arrow keys, and that "Reset view" does not undo a tilt.

### Changed
- For the keyboard and for screen readers: after a choice in the Controls the focus stays on the dropdown; Prices,
  History and a page opened with Enter or Space take the focus when they arrive, within twenty seconds, unless the
  focus has moved meanwhile; Prices and History show a ring inside their box, and Escape gives the focus back to the
  control that opened what it closes, a passage marker included; the "Price history" button of a page used with Enter
  takes the focus into the price drawer; the
  colour choice of the Controls is a group of buttons; the table of a port has a header row; the small trend lines of
  the passages board and the arrow glyphs of the folds are no longer read out; the monthly energy tables say what
  their percentage is against; the message "Weekly port traffic is not available." is announced when it appears. On a tablet, "Reset view" removes a
  rotation of the map, as it does on a desktop screen and on a phone.
- Escape closes one layer for each press: in a Controls dropdown it folds the dropdown and leaves an open price explorer
  or page open (it closed the explorer too); with the price board open it closes the board, gives the focus back to the
  "Price board" button, and the next press closes the explorer (it closed both).
- The "Guide" and "Sources" links of the About tab and the "Notices" link of its Credits give the focus to the tab they
  open (it fell to the page behind the window).
- The first view's data arrive sooner: at the start the page asks for one small file of lanes instead of ten and asks
  for it as soon as its script runs, so that on a slow connection the flows appear about three seconds sooner; the
  country shapes arrive about half a second later. The panels and the map appear as before.
- The page title reads "Commodity Flows Atlas: raw materials, trade and freight", its description says freight, and
  the label of the phone's bottom sheet reads "Commodities, freight, route finder, map layers".
- The note of a corridor share on route pages and in the application reads "Routes that share a country pair show the
  same tonnes; the figures of such routes are not additive" where it asked the reader not to add them up.
- On the map, a click on a port or another icon that lies under a sea lane or a freight route opens the icon, as the
  hover already showed it; where a sea lane and a freight route overlap, the route takes both the hover and the click
  whichever of their files arrived first.
- The price drawer and the History bar no longer cover the last rows of the search results.
- On a tablet, the Tsugaru and Torres passage markers stay where they were at load after a country, lane or route page
  is closed.
- The Route finder scrolls to its answer at once when the system asks for reduced motion.
- Seventeen statements of the vessel-class pages that followed a Wikipedia article now state its facts in the atlas's
  own words; the Suezmax standard vessel's note reads "(Suezmax, read in November 2026)".
- The Sources tab quotes, for the USGS, for nine entries of the EIA, for CEPII's BACI and for the two FAO entries, the
  statement of each publisher on the use of its data, with the address of its page and the date the page was read or
  saved; four entries of the EIA say that the acknowledgment with a publication date that the EIA asks for is not yet
  printed with their figures.

### Corrected
- The note of the field of Safaniya said "Arabian Gulf"; it says "Persian Gulf", the name used everywhere else on the
  map.
- The link of the 404 page leads to the atlas, and no longer to the root of the host. The page for an unknown address
  no longer says that the atlas is a single page: it says "This address does not match any page of Commodity Flows
  Atlas."
- When a part of the atlas cannot be loaded (its file did not arrive, or the site's files changed after the page was
  opened and the page did not reload itself), the panel, or the map where the About window did not open, says "This
  part of the atlas could not be loaded: its file did not arrive, or the site's files have changed since this page was
  opened." where it stayed empty.
- The hover title of the change cell of the stocks table named the stock of a year earlier; it names the month the
  change is measured from.
- Under a line of a country's lists, a note that ends with a full stop is no longer followed by a second one before the
  table's warning (Mexico, crude oil exports).
- The hover texts of the infrastructure chips read "Hide LNG export" and "Show LNG import" where they read "lng".

## Release 12 (2026-12-02)

### Added
- Lane and route pages: the Distance tile names the routing edition and its year ("Atlas estimate · SeaRoute 1.6.0
  · 2026") and the Laden days tile the speed it assumes and the year that speed was set. The same edition is named
  in the alternative-routing box, under the lists of distances of the lane, route and vessel-class pages, under
  the lane table of a commodity page, in the Route finder and in the hover labels of the map; the lane CSV gains a
  column `distance_source`.
- Route pages without a Baltic definition close with a year or a date; lane pages and the Route finder say in which
  month the port pages were read.
- Passage pages: the third quarter of 2026 of the EIA's table on Hormuz (9.1 million barrels a day), Suez (7.1),
  Bab el-Mandeb (6.3) and the Cape of Good Hope (8.7); every "Physical limits" block, every note of an alternative
  route and every opening summary that rests on a page list those pages, each linked at its own address with its
  date or the month it was read.
- Vessel-class pages: every statement of the Constraints and Canals blocks names its page, with its date or the
  month it was read, or says that it is an Atlas rule.
- The About window gives the version of the SeaRoute library and the date of its changelog, and says what the year
  printed with a distance is.

### Changed
- The passage flows that cited a news site are the EIA's own table (supplement of 16 November 2026): Hormuz in the
  second quarter of 2026 reads 5.1 million barrels a day (4.9 before) and the Cape of Good Hope 9.5 (9.4).
- The Panama page's "Physical limits" block gives the beam of each lock system and the Panama Canal Authority's
  draught for the Neopanamax locks, 15.24 m (it gave no draught before), each with its page; the vessel-class pages
  word the canal's limits as the greatest width, beam and draught of a ship.
- The opening summaries of 16 passage pages say only what the pages they name say, in the atlas's own words where
  the page is a Wikipedia article.
- Vessel-class pages: 22 figures whose page carries no date read "read 2026"; the two size bands that rest on a
  page dated 2024 print 2024.
- The page of the Simandou route prints the date its source page carries, 3 December 2025.
- The description of the "Physical flows" switch and the Data freshness tab say that the flows of metallurgical
  coal come from the EIA and the Queensland Government, not from customs data.
- "Copy citation" names the source and the year of the distance, of the laden days, of the flows of a passage page
  and of the year shown on a lane page, and cites a page without a date as read in its month.

### Removed
- Sentences of the passage pages and of the vessel-class pages that no page read supports, among them an
  instruction to check the Suez Canal Authority's limits and a sentence that lent the atlas a comparison it does
  not make; four constraints of vessel classes; typed figures in fifteen route notes.

### Corrected
- The page of the platinum-group metals no longer asks for a file that does not exist.

## Release 11 (2026-12-01)

### Added
- Names on the map: countries (the largest from the first view, the others as the map is zoomed), oceans, seas, bays
  and gulfs, and, from zoom 4.2, ports, terminals, mines, refineries, smelters, fields and stores. The names lie
  under the flows and the icons and take no click.
- "Reset view", a button under the zoom buttons, returns to the first view and leaves the open page open. A scale
  bar in nautical miles appears from zoom 4.
- A layout for tablets (761 to 1,024 px wide): the controls and the pages are columns, one at a time, and the legend
  lies along the bottom.
- The About window, the README and the methodology state which boundaries the map draws (Natural Earth's default
  view) and that the atlas takes no position on the status of any territory; the methodology lists every area that
  Natural Earth marks as disputed, with Natural Earth's note and the shape of the map that holds it.
- Each vessel class has its own dash pattern on the freight routes (long dashes for dry bulk, dash and dot for
  tankers, dots for gas carriers), on the map, in the legend and beside the class's name on the route and
  vessel-class pages. The Container series is dashed in the weekly charts of the passages and of the ports.
- The About window credits the map's lettering (Inter, SIL Open Font License 1.1) and its place names (Natural
  Earth).
- Company figures read from annual reports filed with the SEC: in the lists of main companies of the commodity
  pages and of the vessel-class pages, 25 more entries carry a figure with its year, its basis and a link to the
  filing (oil and gas producers, refiners, LNG, coal, iron ore and steel, fertilisers, tanker and gas-carrier
  fleets); 120 of the 435 entries now have one.

### Changed
- A phone opens on the whole trading world, from the Americas to Japan, where it opened on part of it.
- Particles run on both sides of the Pacific: they are drawn on every copy of the world in view.
- With the system's reduced-motion setting on, the camera moves in one step and the particles stand still.
- The legend draws the five status keys with the rings and badges that the map's icons carry.
- Golar LNG is listed among the LNG producers as an FLNG operator (it left shipping in 2025); Scorpio Tankers
  appears on the Handy tanker page.
- The Method tab says that the trade flows of metallurgical coal come from the EIA and the Queensland Government,
  not from the customs data of CEPII BACI.

### Corrected
- Closing a passage page returns the map to its first view.
- The pages of ten passages without recorded lanes no longer ask for a file that does not exist.
- An unknown board in the address says that the board is not in the atlas catalogue.
- Three company figures keep the significant figures of their filing (Cameco 8,080 t, Barrick 101 t, Albemarle
  220 kt).

## Release 10 (2026-11-26)

### Added
- Freight market now: a page opened from a new row under "Routes by vessel class". For tankers and for dry bulk
  carriers it gives the five passages with the most cargo of that ship type, with the vessels that crossed each and
  PortWatch's estimate of their cargo over the last four weeks against the same four weeks a year earlier, and the
  change in per cent. Below, the Dallas Fed index of global real economic activity and the BLS deep-sea freight
  producer price index, each marked as not a freight rate, and links to the Baltic Exchange, the Shanghai Shipping
  Exchange and the USDA's weekly count of grain vessels and grain ocean rates, of which no value is shown.
- The About window lists the Shanghai Shipping Exchange and the USDA Agricultural Marketing Service among the sources,
  and says that sums and ratios of one source's own published figures are not labelled "Atlas estimate".

### Changed
- The Dallas Fed's index of global real economic activity is credited with the Bank's name first, in its source lines,
  in "Copy citation", in the About window and in the weekly digest of changes and its feed.

## Release 9 (2026-11-25)

### Added
- Port pages: a block "Weekly port traffic" on the 163 ports that IMF PortWatch counts and the atlas could pair with
  it. It draws the weekly series since 2019 by ship type (tanker, dry bulk, container, other) for port calls and for
  PortWatch's estimates of the tonnes exported and imported, gives the last 52 weeks beside the 52 before, and offers
  the series as a CSV. The block names PortWatch's own port where its name differs, and prints PortWatch's own
  warning that ships can switch their transponder off; some series read very low (2 calls in a year at Odesa), and the atlas
  cannot say why.
- The About window credits IMF PortWatch for the port series, says what its weekly sums are, and lists the series
  among the sources read every week.

### Changed
- The eight daily prices from the EIA (Brent, WTI, Henry Hub, New York Harbor gasoline, diesel and heating oil, US
  Gulf Coast jet fuel, Mont Belvieu propane) are credited "EIA (source: Refinitiv)": the EIA's own pages give
  Refinitiv as their source. They are no longer offered as CSV files, because no page read says whether they may
  be redistributed; their charts are unchanged, and the monthly World Bank series keep their download.

## Release 8 (2026-11-25)

### Added
- A voyage calculator on the route pages (259 of the 301 routes: the laden voyages). From the hire, the freight, the
  bunker price and the port figures a visitor types, it gives the days and the fuel of the voyage, the freight that
  covers the hire and the time-charter equivalent of the freight. It starts from the cargo size, the distance and the
  standard vessel the atlas already shows, prints no market rate, and keeps nothing that is typed.
- Port pages: a block "World Port Index" on 138 of the 190 ports, with the depths, the largest vessel, the harbour, the
  tidal range and the pilotage that Publication 150 of the US National Geospatial-Intelligence Agency gives, beside the
  limits of the page each port cites.
- "Report an error" on every page: a button that opens a form on GitHub, filled in with the address of the page.
- The About window shows the release with a link to these notes, and a new tab, "Quality", shows which blocks each of
  the 51 commodity pages holds (362 of the 448 that apply). A commodity page lists the blocks that cannot apply to it,
  with the reason.

## Release 7 (2026-11-25)

### Added
- Metallurgical coal: the Main flows are now 63 flows of 2024 by pair of countries from the exporters' own statistics
  (31 from Queensland's coal sales, 32 from the EIA's exports of the United States), each row with its source.
- Tin: the flow of tin ores from Myanmar to China, which customs data almost miss, is added from China's own import
  declaration (UN Comtrade) for 2017 to 2024 (76.5 kt in 2024), with a table of China's declared imports by origin.
- LNG: cross-check tables of the exports of Australia and of the United States in their own statistics for 2024 (81.2
  and 90.9 Mt, against 78.7 and 73.3 Mt in customs data), and of Australia's exports by market.
- Steel: the world total cited from worldsteel is the later one, 1,848.9 Mt for 2025.

### Changed
- LPG from the United States to Mexico, 2021 to 2024: the customs tonnage looks too high against the United States' own
  statistics, so each year shows an Atlas estimate computed from the volume (4.94, 5.31, 5.06 and 5.28 Mt), with the
  customs figure beside it. For 2024 the lane is the 3.81 Mt that left by vessel (72%). The world LPG tables, the
  pages of the United States and Mexico, the passage estimates and ten LPG routes move with it.
- A route or a main lane of the last release stays while its corridor or pair is in the data.
- Search: "sulfate" and "sulphate" open the same pages. The key figure of an annual price carries its year. The
  Singapore Strait page no longer cites IMF PortWatch, which has no counter there.

### Corrected
- The parts of an estimated share are each rounded from their own value (LPG lanes: 4.2% of the 2024 seaborne tonnage
  is an Atlas estimate, 2.9% from a volume and 1.2% from the declared value).
- Notes that denied lanes the pages have (tin and lead) are gone.

## Release 6 (2026-11-24)

### Added
- Twelve commodity pages. Fertilisers and sulphur: ammonia, ammonium nitrate, UAN, ammonium sulphate, MAP,
  superphosphates, phosphoric acid and potassium sulphate on the existing pages, and new pages for Sulphur and NPK
  fertilisers. Barley, Sorghum, Sunflower and Pulses. Ferrous scrap, Pig iron & DRI, Chromium, Ferro-alloys, Molybdenum
  and Graphite. Each product has its exporters and importers, most have sea lanes (Molybdenum, Graphite and the other
  ferro-alloys have none yet), and the largest have a generated route.
- Ten annual USGS prices (chromite ore, ferro-chromium, ferrosilicon, heavy melting scrap, molybdenum, three kinds of
  natural graphite, sulphur and ammonia). Barley and sorghum, whose monthly series stopped in August 2020, continue
  with the World Bank's annual average.
- 48 more generated routes (168 in all) and 368 more estimates of the shares that cross passages (967 in all, at 20
  passages), with the comparison with IMF PortWatch printed once per ship type.
- Search finds trade names and abbreviations (DRI, HMS, FeCr, SiMn, AN, UAN, MAP, SOP, canola oil).

### Changed
- France has two seaboards for grain, oilseeds and meal (Rouen or La Pallice, and Fos for the Mediterranean and the
  Black Sea); Rouen and Bremen carry a river leg. A pair that is most of a landlocked buyer's imports carries a caveat
  that the cargo probably ends elsewhere.
- A cargo chip names the product when its page holds several. A page for an address that does not exist offers a way
  back.

### Corrected
- Mozambique's "coke" (1.63 Mt in 2024) is left out of the coke tables: the EIA series gives it no coke production.
- A table that holds less than 97% of the customs file says so and names the cause.

## Release 5 (2026-11-24)

### Added
- Baltic benchmark routes: 30 more routes (90 in all, 85 active and 5 ended), each compared with the Baltic Exchange's
  Guide to Market Benchmarks (version 7.09). Each has a definition table (vessel, cargo and quantity, load and
  discharge, index, status and document); an ended route says when it ended and links to its successor.
- Vessel classes: a chemical tanker class for vegetable oils (20 classes in all); 14 classes show a standard vessel
  with its source and year, and 16 classes show the world fleet of their ship type from UNCTADstat (ships, deadweight,
  average age).
- 154 more ports (190 in all) and a new type, storage hub (Cushing, Mont Belvieu). 20 ports have published limits, and
  a largest vessel class where a page gives a dimension of a ship.
- Companies: 156 more entries (403 for 269 companies in all), and 85 more figures dated from the company's own report
  or filing (88 in all); 32 shipping companies on the class pages. Companies are in the search, and a company links to
  the assets it operates.
- Two long freight indicators, each labelled "not a freight rate": the Dallas Fed index of global real economic
  activity and the New York Fed Global Supply Chain Pressure Index.

### Changed
- Several benchmark routes had the wrong ports: they are corrected, and no line crosses land where one did.
- The US freight series is named for what it is, a producer price index of the BLS.
- Size bands of a segment no longer overlap or leave a hole; a lane or a route that shows a class says "typical".
- No ocean freight rate in USD per tonne is published: the free USDA datasets credit a private firm and carry no
  licence, so the four grain routes link to them. Each route page says that Baltic values are proprietary.

## Release 4 (2026-11-23)

### Added
- A page for each country and territory of the index and for the European Union, built from the full tables: every line
  a country has, with its rank, its share and its series by year, the largest exports of all goods, net position,
  customers and suppliers, and a freight block with typical ports and the share of its seaborne trade that crosses each
  passage. The European Union page lists its members.
- A search field over commodities, countries, routes, chokepoints, vessel classes, assets, ports, events and price
  series; CSV downloads on tables, flows, price selections and series, each row with its source and licence; Copy link
  and Copy citation on every page.
- 33 more events (80 in all), each text read against the page it cites, with an events section on the pages they
  concern.
- Energy: monthly crude production by producer, OECD imports by origin, petroleum stocks with days of cover and oil
  demand by month. Agriculture: USDA's 2026/27 forecast beside its 2025/26 estimate and a balance per crop. Metals:
  apparent consumption of refined copper, primary aluminium and crude steel (Atlas estimates) and US net import
  reliance.
- Sea lanes for eight more customs groups: lead, zinc, tin, cobalt, lithium and rare earths among them.

### Changed
- One order for every commodity page: key figures, price and alerts; the core tables open; main flows and seaborne
  lanes; every other block folded to one line. Pages are much shorter.
- Gold, silver and platinum-group metals are not drawn, since they move mostly by air, and the map says so.
- A month without a figure in a source file shows as "no figure", never as zero.

## Release 3 (2026-11-23)

### Added
- Every country in every table: the first 10 rows, a line "Rest of world" so that shares add up to 100%, and "Show
  all". The map colours every country that has a value.
- History by country and year behind the tables, with a History year that tables and country colours follow, a trend
  line on each row and the world total by year. A block of the largest changes between two years.
- Prices: many more series (World Bank columns and indices, annual real prices behind a "Real prices" switch, annual
  USGS prices), a price board with changes over a week, a month, three months, the year and one year, the latest
  price on each commodity page, and spreads and ratios. What each price measures, and the dates its basis changed, are
  drawn on the chart.
- Atlas corridors generated from the table of recorded pairs, so that steel, manganese, alumina, sugar, rice and
  rapeseed have routes; a chokepoint status board with transits and estimated tonnes against the 2023 average.
- Alert banners follow the data (severity from IMF PortWatch transits), and events are linked to commodities, countries
  and assets. "What changed" and the publication calendar of the sources are in the About window, with an Atom feed.
- Infrastructure: many more refineries, fields, LNG import terminals, pipelines, mines and smelters, each with a
  status where a page gives one.

### Changed
- A year without a figure is never read as zero; a figure far out of line with the years around it is shown in the
  note, with its source, and is not ranked.

## Release 2 (2026-11-23)

### Added
- A rule that decides, for every recorded pair of countries, whether it goes by sea, by land or both. Mixed pairs are
  drawn dashed and stay out of seaborne totals. Main lanes are chosen from the latest year; the rest is listed per
  exporter as "Other destinations".
- A table of every recorded pair with its mode, ports, class, distance and passages, which the Route finder answers
  from; it says plainly when a flow is overland, mixed, not routed or not recorded.
- Typical ports given per cargo family, role and coast, each with the basis the reader can see.
- Chokepoint shares as "at least" and "up to", capped by IMF PortWatch volume where it applies.
- A lane page with ports, sources, coast options, passages and alternatives, and a sortable lane table with a CSV
  download.
- Infrastructure on a new schema: nameplate capacity apart from dated production or throughput, each figure with its
  own year, and a status on every asset (operating, damaged, suspended, or "not stated"). History mode dims an asset
  that was not yet open in the selected year.

### Changed
- Natural gas is ranked on EIA volumes in bcm; LNG shows the GIIGNL world total beside the customs total. Crude oil,
  gas and LNG key figures carry a second unit, labelled "Atlas conversion" with its factor.
- Gold, silver and PGM are shown in fine-metal equivalent, with the customs gross weight beside it.

### Corrected
- Wrong ports were replaced (food no longer lands at oil terminals; Libyan crude at Ras Lanuf, Indonesian coal at
  Tanjung Bara), and Iranian crude moved out of "Other Asia".
- Isolated unit-value anomalies of bulk cargoes are re-estimated from the declared value and labelled "Atlas estimate".

## Release 1 (2026-11-22)

- The first public release: the map of physical flows and freight, the commodity, country and chokepoint pages with
  vessels and tonnes for the passages IMF PortWatch covers, the price explorer, History with events to 2026, links, tab
  titles and keyboard use, an About window with sources and licences, and layouts for phones and tablets.
