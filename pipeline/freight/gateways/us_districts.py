"""The loading port of each customs district of the United States, by cargo.

The Census Bureau (for coal the Energy Information Administration) publishes the exports of 2024 by customs district and country of destination
(data/freight/port-split/usa-load.json). A district is not a port: this table names, for each cargo and each district that a destination needs
(ports.measured_districts), the port of the district that ships most of that cargo, with a page that says so. ports.measured_loads() puts the two together: a lane
from the United States loads at the port of the district with the largest share, and shows the two largest when none has half of the tonnage (METHODOLOGY
section 3, "The loading port of a United States export").

DISTRICTS = {(cargo group, district key of the file): (port code, freight zone, (cargo,), "load", source id, page read, note, month the page was read)}

Every row was read twice in December 2026, the second time by a reader who had not seen the first answer. The choice was then compared with a third source, the
tonnage shipped abroad by port in 2024 of the Army Corps of Engineers (Waterborne Commerce Statistics, five year cargo report of each port): it puts the port
first of its district for the cargo in every row where it has a line (it has none for liquefied petroleum gas alone, nor for soybean meal, counted with animal feed).

Three choices need a word.
- The grain and the meal of the district of New Orleans load along the Mississippi, most of them in the Port of South Louisiana, just above New Orleans: the
  point is the one the atlas uses for that port, New Orleans.
- Coal of the district of Norfolk loads at three piers of Hampton Roads, one in Norfolk and two in Newport News: the point is Hampton Roads.
- Coal counted in the district of Seattle crosses the border by rail and loads at Roberts Bank, in British Columbia.
"""

READ = "2026-12"
USACE = "https://ndc.ops.usace.army.mil/wcsc/webpub/#/report-landing/year/2024/region/"
COAL_COUNCIL = "https://nationalcoalcouncil.energy.gov/ncc/sites/default/files/studies/2026/NCC_Coal%20Exports%20Report.pdf"
PORTSL = "https://portsl.com/facts-at-a-glance/"
KALAMA = "https://portofkalama.com/media-center/facts-and-figures/"
AMS = "https://www.ams.usda.gov/sites/default/files/"
TEMCO = "https://www.chsinc.com/news/delivering-results-through-temco-grain-export-terminals/"
COAST_PILOT = "https://nauticalcharts.noaa.gov/publications/coast-pilot/files/"
SIMS = "https://www.simsmm.com/locations/"

# Convent is not in the searoute list. Private code (the UN/LOCODE was not read); the point of the terminal in the Coast Pilot 5, chapter 8.
MANUAL_EXTRA = {
    "USCEN": ("Convent", "USA", -90.84, 30.05),
}

ZONES = {"us-lakes": "US Great Lakes"}
ZONE_OCEAN = {"us-lakes": "atlantic"}

RENAME = {
    "USNYC": "New York and New Jersey",  # searoute: "New York"; the port has terminals on both banks
    "USFPO": "Freeport (Texas)",  # searoute: "Freeport", the name of a port of the Bahamas as well
    "USVAN": "Vancouver (Washington)",  # searoute: "Vancouver", the name of a port of Canada as well
}


def _rows(group, zone_rows):
    return {(group, key): (code, zone, (group,), "load", src, url, note, READ) for key, code, zone, src, url, note in zone_rows}


DISTRICTS = {
    **_rows("coal", [
        ("Baltimore, MD", "USBAL", "us-atlantic", "public-agencies", "https://www.eia.gov/todayinenergy/detail.php?id=61663",
         "Energy Information Administration, 2024: 28% of the coal exports of 2023 left from Baltimore, which has two terminals that 'load coal onto ocean-going vessels'"),
        ("Norfolk, VA", "USHNV", "us-atlantic", "public-agencies", COAL_COUNCIL,
         "National Coal Council, 2026: 'Hampton Roads is the single largest coal export district', with Lamberts Point in Norfolk and two terminals in Newport News"),
        ("Mobile, AL", "USMOB", "us-gulf", "public-agencies", COAL_COUNCIL,
         "The same report: 'The Port of Mobile in Alabama operates the McDuffie Coal Terminal', now exporting mostly metallurgical coal"),
        ("New Orleans, LA", "USCEN", "us-gulf", "port-authorities", "https://portsl.com/wp-content/uploads/2025/02/2024_FourthQ_CY_PortSL_Ton_Stats.pdf",
         "Port of South Louisiana, year 2024: 8,243,789 short tons of coal, lignite and coke exported; its coal terminal is the Convent Marine Terminal"),
        ("Seattle, WA", "CAROB", "canada-west", "public-agencies", COAL_COUNCIL,
         "The same report: the coal of Montana goes by rail to 'Westshore Terminals in Delta (near Vancouver), British Columbia'"),
    ]),
    **_rows("corn", [
        ("17", "USSAV", "us-atlantic", "public-agencies", USACE + "1/location/776",
         "Army Corps of Engineers, 2024: 9,719 short tons of corn shipped abroad from the port of Savannah"),
        ("20", "USMSY", "us-gulf", "port-authorities", PORTSL,
         "Port of South Louisiana, 2025: 25.5 million short tons of maize exported, on the river above New Orleans"),
        ("27", "USLGB", "us-west", "public-agencies",
         "https://agtransport.usda.gov/resource/c353-2zjn.json?%24select=year%2Ccommodity%2Cu_s_port_of_export%2Csum%28mt%29+as+metric_tons&%24where=commodity%3D%27Corn%27"
         "+and+year%3D%272024%27&%24group=year%2Ccommodity%2Cu_s_port_of_export&%24order=metric_tons+desc&%24limit=8",
         "Department of Agriculture, corn exported in containers in 2024: Long Beach 317,661 t, Los Angeles, next to it, 241,830 t (Los Angeles led in 2023 and 2025)"),
        ("29", "USKAM", "us-pnw", "port-authorities", KALAMA,
         "Port of Kalama: about 15 million short tons of grain exported a year; 'Soybeans, corn and wheat are exported from grain facilities at the Port of Kalama'"),
        ("30", "USTIW", "us-pnw", "port-authorities", "https://www.portoftacoma.com/about",
         "Port of Tacoma: its grain terminal on Schuster Parkway 'exports corn and soybeans that come to Tacoma by rail from the Midwest'"),
    ]),
    **_rows("cotton", [
        ("17", "USSAV", "us-atlantic", "port-authorities", "https://gaports.com/press-releases/port-of-savannah-nations-busiest-for-cotton-shipments/",
         "Georgia Ports Authority, 2025: Savannah handled 37% of the United States' cotton exports in the fiscal year 2025"),
        ("19", "USGPT", "us-gulf", "public-agencies",
         AMS + "media/Impacts%20of%20Transportation%20Infrastructure%20on%20the%20U.S.%20Cotton%20Industry.pdf",
         "Study for the Department of Agriculture, 2011: cotton for Central America leaves through Houston, Freeport and Gulfport"),
        ("27", "USLAX", "us-west", "public-agencies", AMS + "LosAngelesPort.pdf",
         "Department of Agriculture, figures of 2017: 47% of the United States' cotton exports left from Los Angeles"),
        ("53", "USHOU", "us-gulf", "public-agencies", AMS + "HoustonPort.pdf",
         "Department of Agriculture, figures of 2017: 179,357 t of cotton, 11% of the country's exports, left from Houston"),
    ]),
    **_rows("ferrous-scrap", [
        ("04", "USBOS", "us-atlantic", "public-agencies", COAST_PILOT + "cp1/CPB1_C11_WEB.pdf",
         "Coast Pilot 1, 2026: a wharf on the Mystic River for the 'shipment of scrap metal', in the port of Boston"),
        ("10", "USNYC", "us-atlantic", "operator-reports", SIMS + "newark-new-jersey-calcutta/",
         "Sims Metal: a deep water yard at Port Newark that loads ships; it has another at Jersey City, in the same port"),
        ("14", "USORF", "us-atlantic", "operator-reports", SIMS + "chesapeake-virginia/",
         "Sims Metal: the yard of Chesapeake, on the harbour of Norfolk, loads containers and bulk ships"),
        ("27", "USLAX", "us-west", "public-agencies", COAST_PILOT + "cp7/CPB7_C04_WEB.pdf",
         "Coast Pilot 7, 2026: iron and steel scrap among the principal exports of the Port of Los Angeles"),
        ("28", "USOAK", "us-west", "public-agencies", COAST_PILOT + "cp7/CPB7_C07_WEB.pdf",
         "Coast Pilot 7, 2026: berth 65 at Oakland, 'Shipment of ferrous scrap metal'"),
        ("29", "USVAN", "us-pnw", "port-authorities", "https://www.portvanusa.com/assets/POV-WelcomeBrochure_2026_Final_WEB.pdf",
         "Port of Vancouver USA, 2026: scrap steel among its top exports, with grain, corn, beans and bulk minerals"),
        ("52", "USMIA", "us-atlantic", "public-agencies", USACE + "1/location/1992",
         "Army Corps of Engineers, 2024: 339,817 short tons of iron and steel scrap shipped abroad from PortMiami"),
        ("53", "USHOU", "us-gulf", "trade-press", "https://www.waterwaysjournal.net/2021/05/04/tri-coastal-trading-to-open-houston-facility/",
         "Waterways Journal, 2021: a yard at Houston that processes ferrous scrap and stages it for deep-draft ships"),
    ]),
    **_rows("lpg", [
        ("11", "USMAH", "us-atlantic", "operator-reports",
         "https://www.energytransfer.com/wp-content/uploads/2023/05/Marcus-Hook-Terminal_fact-sheet_updated-Jan-2023.pdf",
         "Energy Transfer, 2023: up to 400,000 barrels a day of propane, ethane, butane and natural gasoline shipped from Marcus Hook"),
        ("21", "USBPT", "us-gulf", "operator-reports", "https://www.energytransfer.com/wp-content/uploads/2026/10/EnergyTransfer_Nederland_V1_July-2026.pdf",
         "Energy Transfer, 2026: propane and butane loaded at Nederland, on the Neches between Beaumont and Port Arthur"),
        ("53", "USHOU", "us-gulf", "operator-reports", "https://www.enterpriseproducts.com/operations/natural-gas-liquids/",
         "Enterprise Products: its terminal on the Houston Ship Channel loads propane and butane onto several tankers at once"),
    ]),
    **_rows("refined-products", [
        ("20", "USGDH", "us-gulf", "public-agencies", COAST_PILOT + "cp5/CPB5_C08_WEB.pdf",
         "Coast Pilot 5, 2026: at Good Hope, in the Port of South Louisiana, five wharves of Valero for 'the receipt and shipment of crude oil and petroleum products'; "
         "Garyville, upriver in the same port, ships those of Marathon"),
        ("21", "USBPT", "us-gulf", "public-agencies", "https://www.txdot.gov/content/dam/docs/division/mrd/port-profiles/2026/2026-pmp-port-of-beaumont-profile.pdf",
         "Texas Department of Transportation, 2026: petroleum products first among the exports of the Port of Beaumont"),
        ("28", "USRIC", "us-west", "public-agencies", COAST_PILOT + "cp7/CPB7_C07_WEB.pdf",
         "Coast Pilot 7, 2026: the Long Wharf of Chevron at Richmond, 'Receipt and shipment of petroleum products'"),
        ("53", "USHOU", "us-gulf", "public-agencies", COAST_PILOT + "cp5/CPB5_C10_WEB.pdf",
         "Coast Pilot 5, 2026: petroleum and petroleum products first among the principal exports of the Port of Houston"),
    ]),
    **_rows("rice", [
        ("20", "USMSY", "us-gulf", "public-agencies", AMS + "NewOrleansPort.pdf",
         "Department of Agriculture, figures of 2017: 1,855,704 t of rice, 68% of the country's exports by sea, left from the river ports of New Orleans"),
        ("28", "USOAK", "us-west", "public-agencies", AMS + "OaklandPort.pdf",
         "Department of Agriculture, figures of 2017: 372,871 t of rice left from Oakland, mostly for Japan, China and South Korea"),
        ("53", "USFPO", "us-gulf", "public-agencies", USACE + "2/location/2408",
         "Army Corps of Engineers, 2024: 58,212 short tons of rice shipped abroad from Port Freeport, against 52,473 from Houston (which led from 2020 to 2023 and in 2025)"),
    ]),
    **_rows("sorghum", [
        ("29", "USKAM", "us-pnw", "operator-reports", TEMCO, "CHS, 2023: sorghum among the grains of the export terminal of TEMCO at Kalama"),
        ("53", "USCRP", "us-gulf", "public-agencies", AMS + "media/GTR12172026.pdf",
         "Department of Agriculture, 17 December 2026: about half of the sorghum sold to China moves through Corpus Christi"),
    ]),
    **_rows("soybeans", [
        ("10", "USNYC", "us-atlantic", "public-agencies", AMS + "NewYorkNewJerseyPort.pdf",
         "Department of Agriculture, figures of 2017: soybeans first among the farm exports of the Port of New York and New Jersey"),
        ("14", "USORF", "us-atlantic", "public-agencies", AMS + "NorfolkPort.pdf",
         "Department of Agriculture, figures of 2017: soybeans first among the farm exports of the Port of Norfolk"),
        ("19", "USMOB", "us-gulf", "port-authorities", "https://alports.com/wp-content/uploads/2026/06/Project-Narrative.pdf",
         "Alabama Port Authority, 2026: soybeans among the major outbound cargoes of the Port of Mobile in 2025"),
        ("20", "USMSY", "us-gulf", "port-authorities", PORTSL,
         "Port of South Louisiana, 2025: 17.3 million short tons of soybeans exported, on the river above New Orleans"),
        ("27", "USLAX", "us-west", "public-agencies", AMS + "LosAngelesPort.pdf",
         "Department of Agriculture, figures of 2017: animal feed, soybeans and cotton lead the farm exports of Los Angeles"),
    ]),
    **_rows("soymeal", [
        ("14", "USORF", "us-atlantic", "operator-reports", "https://www.perdueagribusiness.com/international-services/",
         "Perdue AgriBusiness: soybean meal exported from its deep-water terminal at Chesapeake, on the harbour of Norfolk"),
        ("20", "USMSY", "us-gulf", "public-agencies", AMS + "media/GTR09252025.pdf",
         "Department of Agriculture, 25 September 2025: about 45% of the soybean meal exported from 2020 to 2024 was shipped from New Orleans"),
        ("27", "USLAX", "us-west", "public-agencies", AMS + "media/GTR03062025.pdf",
         "Department of Agriculture, 6 March 2025: 51% of the meal exported in containers left from Los Angeles and Long Beach, Los Angeles first"),
        ("29", "USLOG", "us-pnw", "public-agencies", AMS + "media/GTR01252024.pdf",
         "Department of Agriculture, 25 January 2024: soybean meal exported from the terminal of EGT at Longview"),
        ("30", "USGRH", "us-pnw", "public-agencies", AMS + "media/GTR01252024.pdf",
         "The same report: Grays Harbor, at Aberdeen, is the first export port for soybean meal on the west coast"),
    ]),
    **_rows("wheat", [
        ("20", "USMSY", "us-gulf", "port-authorities", PORTSL,
         "Port of South Louisiana, 2025: 1.9 million short tons of wheat exported, on the river above New Orleans"),
        ("29", "USKAM", "us-pnw", "port-authorities", KALAMA,
         "Port of Kalama: about 15 million short tons of grain exported a year; 'Soybeans, corn and wheat are exported from grain facilities at the Port of Kalama'"),
        ("35", "USDLH", "us-lakes", "port-authorities", "https://duluthport.com/news/seasons-first-saltie-scheduled-to-arrive-wednesday/",
         "Duluth Seaway Port Authority, 2022: spring and durum wheat loaded at Superior for Italy"),
        ("53", "USHOU", "us-gulf", "public-agencies", AMS + "media/GTR05012025.pdf",
         "Department of Agriculture, 1 May 2025: 42% of the hard red winter wheat left from the Texas Gulf, that is Houston"),
    ]),
}

# For a destination that the file does not have (a pair of the route finder that is no lane) the ordinary rules choose. Three cargoes have no row of their own in
# the other modules, and sorghum has only that of the grains: these are the ports of the districts with the most tonnage of 2024 to all destinations, in order.
G = {
    "USA": [DISTRICTS[(group, key)] for group, keys in (
        ("refined-products", ("53", "20", "21")),
        ("ferrous-scrap", ("10", "27", "28")),
        ("cotton", ("27", "17", "53")),
        ("sorghum", ("53", "29")),
    ) for key in keys],
}
