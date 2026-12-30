"""
Gateways of the multi-coast countries and of the dry-bulk and metal cargoes, the coast rules and the freight zones
(package E4b of the trade-engine repair; plan section 2.4).

Plain data, no import of the other pipeline modules, so that ports.py can load it without a circular import.

G = {iso3: [(code, zone, families, role, src, url, note), ...]}
  families  segments of ports.SEGMENT (coal, ore, grain, fert, box, ...) or group ids ("iron-ore", "copper-ore",
            "alumina"): a row that names the group beats a row that names its segment
  role      "load", "discharge" or "both"
  src, url  a source id of data/sources.json and the page read; rows adapted from Wikipedia are CC BY-SA 4.0
  The first row of a family and role of a country is its principal gateway; the others are its coast options.
ZONES       freight zones (id -> name); written to data/freight/zones.json by build_lanes.py
ZONE_OCEAN  zone -> "atlantic" | "pacific" where a zone lies on one side only. "pacific" is the Indo-Pacific side
            (the test of routing.indo_pacific: east of 20 E except the Mediterranean, Black Sea and Baltic, and the
            Pacific coast of the Americas). Zones that straddle (s-africa, e-africa, red-sea) are left out and the
            ports.ocean_of() test reads the port's own coordinates.
COAST_RULES the geographic rules that choose a gateway from the other end of the pair (ports.assign()). Every rule is
            an Atlas assumption: it carries its reason and, where a page was read, the page.

How a row was admitted. Each page was read on 22 November 2026 (English Wikipedia). A family is on a row only when
the page names that cargo or a cargo of that family ("bulk cargoes" or "dry bulk" alone names none; a "container
terminal" or "container port" is general cargo, `box`). A row whose page does not say what the port ships is not
committed; UNSOURCED keeps the cargoes that are still without a port, with the reason. Nothing here comes from memory.

Sourcing pass FE4b (pages read on 23 November 2026, English Wikipedia): the rows of iron ore, coal, bauxite and manganese
that follow the first passes (China, Indonesia, India, Peru, South Africa, Guinea, Canada, Sierra Leone, Mauritania,
Mozambique, Sweden, Germany, the Netherlands, Pakistan, Egypt). A row of a country that has a load row but no discharge
row for a family is also the loader's answer for the other role (ports.candidates), which is why a rule keeps Indonesian
coal imports off the Tanjung Bara loading terminal.
"""

W = "https://en.wikipedia.org/wiki/"
CMP = "https://www.cmp.cl/reporte-sostenibilidad/assets/img/pdfs/Reporte-de-Sostenibilidad-CMP-2025.pdf"

ZONES = {
    "us-gulf": "US Gulf",
    "us-atlantic": "US Atlantic coast",
    "us-pnw": "US Pacific Northwest (Columbia River, Puget Sound)",
    "us-west": "US Pacific coast south of Puget Sound",
    "canada-east": "Canada east (St Lawrence, Maritimes)",
    "canada-west": "Canada west (British Columbia)",
    "mexico-gulf": "Mexico, Gulf coast",
    "mexico-pacific": "Mexico, Pacific coast",
    "cam-caribbean": "Central America, Caribbean coast",
    "cam-pacific": "Central America, Pacific coast",
    "caribbean": "Caribbean and north coast of South America",
    "ecsa": "East coast South America",
    "wcsa": "West coast South America",
    "nw-europe": "North-West Europe (Skaw to Brest)",
    "baltic": "Baltic",
    "med": "Mediterranean",
    "black-sea": "Black Sea",
    "meg": "Middle East Gulf (inside Hormuz)",
    "red-sea": "Red Sea",
    "wc-india": "India and Pakistan, west coast",
    "ec-india": "India and Bangladesh, east coast",
    "sea": "South-East Asia",
    "s-china": "South China",
    "n-china": "North China",
    "e-china": "East China (Shanghai, Ningbo)",
    "japan-korea": "Japan and Korea",
    "w-australia": "Western Australia",
    "e-australia": "Eastern Australia",
    "waf": "West Africa",  # from Dakar to Douala, the range of the Baltic Exchange's routes
    "morocco": "Morocco, Atlantic coast",
    "mauritania": "Mauritania",
    "c-africa": "Central Africa (Kribi to Angola)",
    "s-africa": "Southern Africa",
    "e-africa": "East Africa",
    "russia-far-east": "Russian Far East",  # also declared by gateways/energy.py
}

ZONE_OCEAN = {
    "us-gulf": "atlantic", "us-atlantic": "atlantic", "us-pnw": "pacific", "us-west": "pacific",
    "canada-east": "atlantic", "canada-west": "pacific", "mexico-gulf": "atlantic", "mexico-pacific": "pacific",
    "cam-caribbean": "atlantic", "cam-pacific": "pacific", "caribbean": "atlantic", "ecsa": "atlantic",
    "wcsa": "pacific", "nw-europe": "atlantic", "baltic": "atlantic", "med": "atlantic", "black-sea": "atlantic",
    "meg": "pacific", "wc-india": "pacific", "ec-india": "pacific", "sea": "pacific", "s-china": "pacific",
    "n-china": "pacific", "e-china": "pacific", "japan-korea": "pacific", "w-australia": "pacific",
    "e-australia": "pacific", "waf": "atlantic", "morocco": "atlantic", "mauritania": "atlantic", "c-africa": "atlantic",
    # zones added by the energy module (gateways/energy.py)
    "n-australia": "pacific", "gulf-of-oman": "pacific", "taiwan": "pacific", "arctic-russia": "atlantic",
    "russia-far-east": "pacific",
}

# Ports that the searoute list lacks or misplaces: code -> (name, iso3, lon, lat), same shape as ports.MANUAL.
MANUAL_EXTRA = {
    # searoute puts PAMIT at -79.602, 9.612, 41 km from the terminal; these are the coordinates of the page of the row
    "PAMIT": ("Manzanillo International Terminal (Colon)", "PAN", -79.882, 9.362),
    # searoute puts IDTBA at 117.650 E, 0.531 N, 8 km from the terminal; these are the coordinates of the page of the row
    "IDTBA": ("Tanjung Bara Coal Terminal", "IDN", 117.704, 0.586),    # Tanjung_Bara: 0.5860222 N 117.7037056 E
    # Dhamra is not in the searoute list. Private code (the UN/LOCODE was not read); coordinates of the Dhamra_Port page
    "INDHA": ("Dhamra", "IND", 86.963, 20.823),                        # Dhamra_Port: 20.82333 N 86.96278 E
    # the ore terminal stands 23 km north of the searoute point of Caldera, in the same commune
    "CLCLD": ("Punta Totoralillo (Caldera)", "CHL", -70.8157, -26.8544),
}

# Display names: the searoute list names this point after one terminal.
RENAME = {
    "CAVAN": "Vancouver",   # searoute: "Vancouver Centerm Terminal", a container terminal; the point is the port's
    "ZAZBA": "Ngqura (Coega)",   # searoute: "Coega"; the page of the row is Port of Ngqura, at the same place
}

G = {
    # ------------------------------------------------------------------ North America
    "USA": [
        ("USKAM", "us-pnw", ("grain",), "load", "wikipedia", W + "Kalama,_Washington",
         "Port of Kalama: TEMCO loads over 125 oceangoing vessels a year with soybeans, corn and wheat for export (China, South-East Asia, Central America, Middle East). Columbia River grain terminals; searoute names the port Kalama"),
        ("USHNV", "us-atlantic", ("coal",), "load", "wikipedia", W + "Hampton_Roads",
         "Hampton Roads: 'the U.S. leader in coal exports', coal piers at Lambert's Point (Norfolk) and Newport News; searoute port Hampton Roads"),
        ("USBAL", "us-atlantic", ("coal",), "load", "wikipedia", W + "Port_of_Baltimore",
         "Port of Baltimore 'handles one-fourth of the country's coal exports'"),
        ("USMOB", "us-gulf", ("coal",), "load", "wikipedia", W + "Port_of_Mobile",
         "Port of Mobile: McDuffie Terminal is one of the largest coal terminals; fourth largest US coal exporter in 2012"),
    ],
    "CAN": [
        ("CAVAN", "canada-west", ("coal",), "load", "wikipedia", W + "Roberts_Bank_Superport",
         "Roberts Bank (Westshore Terminals), part of the Port of Vancouver: 'the busiest single coal export terminal in North America'; the searoute point Vancouver stands for the port"),
        ("CASEI", "canada-east", ("iron-ore",), "load", "wikipedia", W + "Sept-%C3%8Eles,_Quebec",
         "Sept-Iles: iron ore from Schefferville and Labrador (Iron Ore Company of Canada) 'was transported on this railway and shipped from the Port of Sept-Iles'; in the history of the town (1950s to 1981) the iron ore business made the Sept-Iles seaport second in Canada only to Vancouver by yearly tonnage; today 'iron ore concentrate from IOC activities in Labrador City ... are shipped to many markets around the world from Sept-Iles port facilities'. Port-Cartier (CAPCA), also an iron-ore port on its page, is not a row: the page gives no share"),
    ],
    # ------------------------------------------------------------------ South America
    "BRA": [
        ("BRTUB", "ecsa", ("iron-ore",), "load", "wikipedia", W + "Port_of_Tubar%C3%A3o",
         "Port of Tubarao: created by Vale 'to export iron ore from the Iron Quadrangle'; the world's largest iron-ore port in 2007"),
        ("BRPMA", "ecsa", ("iron-ore",), "load", "wikipedia", W + "Ponta_da_Madeira",
         "Ponta da Madeira, Sao Luis (Maranhao): a private Vale port, 'a large iron ore loading port', one of the few terminals suited to the ultra large Valemax ships. Second iron-ore gateway after Tubarao (the shares are not documented, so the options are open)"),
        ("BRVLC", "ecsa", ("alumina",), "load", "wikipedia", W + "Barcarena,_Par%C3%A1",
         "Barcarena (Para) has a port, and the page shows Norsk Hydro's Alunorte facility (the alumina refinery, Wikipedia: Barcarena water contamination); searoute names the port Vila do Conde. That the cargo leaves from the Vila do Conde terminals is read from the two pages together", "plant"),
        ("BRVIX", "ecsa", ("spodumene",), "load", "trade-press", "https://diariodocomercio.com.br/economia/sigma-exporta-maior-carregamento-litio-minas/",
         "Diario do Comercio (6 February 2024, read on 23 November 2026): about 22,000 t of Sigma Lithium's 'green lithium' from the Grota do Cirilo complex 'were shipped to the Port of Vitoria, in Espirito Santo, bound for China' (translated from Portuguese)"),
    ],
    "CHL": [
        # The order is that of the tonnes that CMP shipped in 2025 (it makes almost all the iron ore that Chile exports).
        ("CLCLD", "wcsa", ("iron-ore",), "load", "company-reports", CMP,
         "CMP, sustainability report 2025: 7.5 million t shipped from Punta Totoralillo, in the commune of Caldera", "2026-12"),
        ("CLHSO", "wcsa", ("iron-ore",), "load", "company-reports", CMP,
         "The same report: 5.8 million t through Guacolda II, in Huasco; 150,000 to 200,000 t a ship (page 22)", "2026-12"),
        ("CLGYC", "wcsa", ("iron-ore",), "load", "company-reports", CMP,
         "The same report: 2.0 million t of the El Romeral mine shipped from Guayacan (Coquimbo)", "2026-12"),
    ],
    "PER": [
        ("PESNX", "wcsa", ("iron-ore",), "load", "wikipedia", W + "Mineral_industry_of_Peru",
         "Two pages read together: Shougang Hierro Peru is 'Peru's sole iron ore producer' in the Marcona District (iron ore exports 6.7 Mt in 2006), and the page lists San Nicolas among the 'important mineral industry ports'; the page https://en.wikipedia.org/wiki/San_Juan_de_Marcona places the mining camp 'around the port of San Juan'. Neither page says in one sentence that the ore is loaded at San Nicolas. Callao is not an iron-ore port on the pages read"),
    ],
    "COL": [
        ("COPBO", "caribbean", ("coal",), "load", "wikipedia", W + "Cerrej%C3%B3n",
         "Puerto Bolivar, the Cerrejon coal port: 'the largest coal-export port in Latin America'"),
    ],
    "MEX": [
        ("MXZLO", "mexico-pacific", ("copper-ore",), "load", "wikipedia", W + "Port_of_Manzanillo",
         "Port of Manzanillo: 'the principal exports are beer, cars, cement, sugar, copper, steel tubes' (the page does not say in what form the copper leaves)"),
    ],
    # ------------------------------------------------------------------ Oceania
    "AUS": [
        ("AUNTL", "e-australia", ("coal",), "load", "wikipedia", W + "Port_of_Newcastle",
         "Port of Newcastle: 'the world's busiest coal export port'"),
        ("AUHPT", "e-australia", ("coal",), "load", "wikipedia", W + "Hay_Point,_Queensland",
         "Hay Point has two bulk coal terminals (Dalrymple Bay and Hay Point Coal Terminal), Queensland"),
        ("AUGLT", "e-australia", ("coal", "alumina"), "load", "wikipedia", W + "Port_of_Gladstone",
         "Port of Gladstone: fourth largest coal exporting terminal; major exports include coal and alumina"),
        ("AUPHE", "w-australia", ("iron-ore",), "load", "wikipedia", W + "Port_Hedland",
         "Port Hedland: exported 519 Mt of iron ore in 2017-18; one of three major Pilbara iron-ore ports"),
        ("AUWEI", "e-australia", ("bauxite",), "load", "wikipedia", W + "Weipa",
         "Weipa: 'the Port of Weipa is mainly involved in exports of bauxite'"),
        ("AUTSV", "e-australia", ("copper-ore", "zinc-ore", "lead-ore"), "load", "wikipedia", W + "Port_of_Townsville",
         "Port of Townsville: 'the number one port in Australia for exports in copper, zinc, lead and sugar' (concentrates)"),
        # Spodumene (pages read on 23 November 2026). The order follows the loadings of September 2025 on the Argus page
        # (Bunbury about 230,000 t, Port Hedland 166,200 t, Esperance 49,200 t); one month is no annual share, so the
        # three ports are options.
        ("AUBUY", "w-australia", ("spodumene",), "load", "company-reports",
         "https://www.sec.gov/Archives/edgar/data/915913/000091591325000024/exhibit961greenbushes202.htm",
         "Greenbushes technical report summary (RPM Global for Albemarle, SEC filing, FY2025): 'transport of the spodumene concentrate is primarily by truck to the Port of Bunbury, located 90 km west of the site, for export'. Argus (https://www.argusmedia.com/en/news-and-insights/latest-market-news/2745299-australia-s-lithium-loadings-hit-2025-peak-in-september): 'lithium shipments loaded at Bunbury come from the Greenbushes mine'"),
        ("AUPHE", "w-australia", ("spodumene",), "load", "trade-press",
         "https://www.mining-technology.com/projects/pilgangoora-lithium-tantalum-project-pilbara/",
         "Mining Technology, Pilgangoora project (15 September 2023): 'the obtained spodumene is transported to the Wedgefield bulk storage facility in Port Hedland for shipping'. Argus (September 2025 loadings): Mineral Resources 'transports the spodumene from its Wodgina site to Port Hedland for export'"),
        ("AUEPR", "w-australia", ("spodumene",), "load", "trade-press",
         "https://www.argusmedia.com/en/news-and-insights/latest-market-news/2745299-australia-s-lithium-loadings-hit-2025-peak-in-september",
         "Argus, Australia's lithium loadings (September 2025): Mineral Resources 'transports the spodumene out of its Mount Marion operation ... to Esperance for export'; Esperance Port loaded a little over 49,200 t of lithium in the month"),
    ],
    # ------------------------------------------------------------------ Asia
    "IND": [
        # Iron ore: the ministry gives what each major port moves overseas, and the ports of each state outside them together. The largest first: Paradip, then Dhamra, which its
        # page names for the ore of Odisha, then Mormugao. Until 30 December 2026 Dhamra came first, on a page that speaks of the future.
        ("INPRT", "ec-india", ("iron-ore",), "load", "public-agencies",
         "https://shipmin.gov.in/sites/default/files/Update%20on%20Indian%20Ports%20Sector%20upto%2031.03.2025_0.pdf",
         "Ministry of Ports, Shipping and Waterways of India, Update on Indian Ports Sector up to 31 March 2025, Annexure III: iron ore and pellets moved overseas in 2024-25, in thousand tonnes: Paradip 15,426, "
         "Mormugao 2,121, New Mangalore 988, Visakhapatnam 694 (the two directions together)", "2026-12"),
        ("INDHA", "ec-india", ("iron-ore",), "load", "wikipedia", W + "Dhamra_Port",
         "Dhamra: berths built for 'import of coking coal, steam coal, thermal coal and limestone, and export of iron ore and steel'; 'the port will be used to export iron ore from a nearby mineral belt'. The ministry's report of March 2025 has 10,647 thousand tonnes of iron ore moved overseas in 2024-25 for the two ports of Odisha outside the major ones, Dhamra and Gopalpur"),
        ("INMRM", "wc-india", ("iron-ore",), "load", "public-agencies",
         "https://shipmin.gov.in/sites/default/files/Update%20on%20Indian%20Ports%20Sector%20upto%2031.03.2025_0.pdf",
         "The same report: 2,121 thousand tonnes of iron ore and pellets moved overseas at Mormugao in 2024-25, 3,460 the year before (the two directions together)", "2026-12"),
        ("INVTZ", "ec-india", ("iron-ore", "manganese"), "both", "wikipedia", W + "Visakhapatnam_Port",
         "Visakhapatnam: 'iron ore, manganese ore, steel products, general cargo, coal and crude oil are the main commodities handled at this port' (the page does not say in which direction)"),
        ("INMRM", "wc-india", ("manganese",), "load", "wikipedia", W + "Mormugao_Port",
         "Mormugao: 'MPT has berths for coal and iron ore'; the port 'briefly became the leading iron ore exporting port in India', about 54.5 Mt of iron ore in 2010-11 (a figure of that year, not of 2024); the page also says the port exports manganese and bauxite"),
        ("INKRI", "ec-india", ("coal",), "discharge", "wikipedia", W + "Krishnapatnam_Port",
         "Krishnapatnam Port: a mechanised coal berth in phase 1; 'coal is now the primary commodity handled by the port'"),
        ("INMUN", "wc-india", ("coal",), "discharge", "wikipedia", W + "Mundra_Port",
         "Mundra Port: service agreement with Tata Power 'to produce power for handling coal cargo imports'; open storage for coal"),
    ],
    "CHN": [
        ("CNCFD", "n-china", ("coal",), "discharge", "wikipedia", W + "Caofeidian",
         "Caofeidian: 'a large coal and ore discharging port, one of the prime ports of Northern China'"),
        ("CNTAO", "n-china", ("iron-ore",), "discharge", "wikipedia", W + "Port_of_Qingdao",
         "Qingdao: 'also has a large terminal for handling iron ore' (the page says handling, not discharge; China is an importer of iron ore). The page names no other ore, so nickel, copper and zinc ore keep the legacy entry"),
        ("CNRZH", "n-china", ("iron-ore", "bauxite"), "discharge", "wikipedia", W + "Rizhao",
         "Rizhao: 'the seaport serves as a site for loading and unloading iron ore and coal'; 'other products passing through the harbor include cement, nickel, bauxite'. Coal is on the page but not a row here: the Caofeidian row and the South China rule stand for Chinese coal. The page gives no share between Qingdao and Rizhao: options"),
        ("CNHUA", "s-china", ("coal",), "discharge", "wikipedia", W + "Port_of_Guangzhou",
         "Port of Guangzhou (searoute point Huangpu, the page's coordinates): 'many agricultural, industrial and manufactured products are shipped through the port which include oil, coal, grain, chemical fertilizer, steel, ore and automobiles' (the page does not say in which direction; Chinese coal at sea is an import). Replaces Zhanjiang, whose page names iron ore only, as the South China coal port"),
        # No page and no free statistic ranks the ports for grain. The northern coast is first, as before the sourcing pass
        # (the Tianjin row of the legacy table was on it): moving all of China's grain (about 120 Mt) to the south coast
        # on the order of two rows would have changed the route of the US, Canadian and Australian grain, and a ranking needs
        # a page. Guangzhou is the option on the south coast.
        ("CNLYG", "n-china", ("grain",), "discharge", "wikipedia", W + "Port_of_Lianyungang",
         "Lianyungang: 'special terminals: crude oil, bulk grain, containers, liquid chemicals' (direction not given; grain at sea is an import of China). First because it is on the northern coast, where the grain went before; no page ranks it against Guangzhou: options"),
        ("CNHUA", "s-china", ("grain",), "discharge", "wikipedia", W + "Port_of_Guangzhou",
         "Port of Guangzhou: grain is among the products shipped through the port (direction not given; grain at sea is an import of China). The Tianjin page names no grain. The option on the south coast"),
    ],
    "IDN": [
        ("IDTBA", "sea", ("coal",), "load", "wikipedia", W + "Tanjung_Bara",
         "Tanjung Bara Coal Terminal: 'a coal loading port', four concrete wharves, owned by Kaltim Prima Coal; 'Taboneo (Banjarmasin) and Tanjung Bara (TBCT) are among the largest coal loading ports of Indonesia'. Replaces Samarinda, whose page names a container port and 'abandoned coal mines'. One port among many (the page gives no share): Taboneo has no coordinates on the page read"),
        ("IDAMA", "sea", ("copper-ore",), "load", "wikipedia", W + "Grasberg_mine",
         "Grasberg: the copper-gold concentrate slurry goes by pipeline to the seaport of Amamapare, is dried and shipped. Batu Hijau (Benete, Sumbawa) is the second concentrate port and is not committed: no coordinates were read"),
    ],
    # ------------------------------------------------------------------ Africa
    # FNCA (review GNC3.2): the steel works of Turkey sit on three coasts and the groups that feed them (scrap, pig iron, direct-reduced iron) had only the
    # general port of the country (Mersin), so the largest flows from the Black Sea were refused as "port on the other coast". The pages are the English
    # Wikipedia, read on 24 November 2026: they name the steel works and the port that serves them, not the cargo of the berth. FNCE: the eighth
    # element "plant" gives these rows their own basis, "page names the plant, not the cargo", in both directions (the page gives none).
    "TUR": [
        ("TRERE", "black-sea", ("ferrous-scrap", "pig-iron", "dri"), "both", "wikipedia", W + "Erdemir",
         "Erdemir: its main steel plant is at Karadeniz Eregli on the Black Sea shore and 'operates a large seaport, the Port of Erdemir, to import and export materials' (the page names no cargo); the Eregli page says the town is 'the home of Erdemir, an important steel plant of Turkey' with a large natural harbour", "plant"),
        ("TRISK", "med", ("ferrous-scrap", "pig-iron", "dri"), "both", "wikipedia", W + "Erdemir",
         "Erdemir 'also acquired the steel plant at Iskenderun, Hatay Province in southern Turkey' (Isdemir, named on the page among the largest emitters of the country's steelmakers); the page names the plant, not its port or the cargo it takes; the page gives no direction (FNCE: the row was a discharge row, and Turkish scrap and pig iron exports to the Mediterranean loaded at Izmir, the general port)", "plant"),
    ],
    "ZAF": [
        ("ZARCB", "s-africa", ("coal",), "load", "wikipedia", W + "Port_of_Richards_Bay",
         "Port of Richards Bay: the Richards Bay Coal Terminal, the largest coal export facility in Africa"),
        ("ZASDB", "s-africa", ("iron-ore",), "load", "wikipedia", W + "Saldanha_Bay",
         "Saldanha Bay: 'the port developed into a modern harbour only recently, when it became necessary to facilitate the export of iron ore from the Northern Cape'; a deepwater jetty 'to accommodate Capesize ore carrier ships'; the Sishen-Saldanha railway line page: 'primarily to transport iron ore (60 million tonnes per year)'"),
        # Manganese ore: until 30 December 2026 the row of Ngqura stood alone, on a page that speaks of a terminal to come.
        ("ZAPLZ", "s-africa", ("manganese",), "load", "public-agencies",
         "https://pmg.org.za/committee-question/17417/",
         "Reply of the Minister of Public Enterprises to question NW2416, 7 January 2022, with Transnet's figures: 8,347,956 t of manganese ore shipped from the Port of Port Elizabeth in 2020/21, against 2,918,683 t from the Port of Ngqura", "2026-12"),
        ("ZASDB", "s-africa", ("manganese",), "load", "operator-reports",
         "https://www.transnet.net/SubsiteRender.aspx?id=25659135",
         "Transnet Freight Rail, financial year 2025/26: 'The Sishen-Saldanha flow accounts for 30.2% of Manganese exports'; Port Elizabeth has 64.5% of the export capacity", "2026-12"),
        ("ZAZBA", "s-africa", ("manganese",), "load", "public-agencies",
         "https://pmg.org.za/committee-question/17417/",
         "The same reply of the Minister: 2,918,683 t of manganese ore shipped from the Port of Ngqura in 2020/21, and none before 2018/19", "2026-12"),
    ],
    "GIN": [
        ("GNKMS", "waf", ("bauxite",), "load", "wikipedia", W + "Kamsar",
         "Kamsar: 'Port Kamsar handles significant part of the world's bauxite production'; ships go 'direct to the quay of Guinea Bauxite Company for loading bauxites'; a railway feeds bauxite from the Sangaredi mine"),
    ],
    "SLE": [
        ("SLPEP", "waf", ("iron-ore",), "load", "wikipedia", W + "Pepel",
         "Pepel: 'a port in the Sierra Leone River used for shipping bulk iron ore'; railway to the Marampa iron ore mine"),
    ],
    "MRT": [
        ("MRNDB", "mauritania", ("iron-ore",), "load", "wikipedia", W + "Nouadhibou",
         "Nouadhibou: the harbour facilities lie at Port Mineralier; 'near the harbor is the terminus of Mauritania's only railway line, which mainly brings iron ore from the mining areas near Fderik and Zouerat'. The page does not say in so many words that the ore is loaded there"),
    ],
    "MOZ": [
        # The pages name Beira and Nacala for the coal of the Moatize basin (Mozambique's coal mines); Maputo and Matola are
        # not rows: the Matola page says coal is exported from there without saying whose coal, and the Maputo page puts
        # it in the future tense. The order is not a ranking: no page gives shares, so Beira, the older line, is first.
        ("MZBEW", "e-africa", ("coal",), "load", "wikipedia", W + "Moatize",
         "Moatize: Vale's concession of 2006 was to 'export coal via rail to Beira, a Mozambican port'; the Sena railway links Moatize to the port city of Beira (the page does not give tonnages)"),
        ("MZMNC", "e-africa", ("coal",), "load", "wikipedia", W + "Moatize",
         "Moatize: 'the Nacala railway, connecting the Moatize basin with a new coal harbour at Nacala-a-Velha started operating in 2015'; the Nacala page: 'a coal terminal, operated by the Port of Nacala, is located in the town of Nacala-a-Velha' on the other side of the bay. The searoute point Nacala stands for the bay's port"),
    ],
    # Bosnia and Herzegovina has no port of its own (20 km of coast): its sea outlet is Ploce, in Croatia (TRANSIT of
    # gateways/energy.py, fuel row in the same module). The page names the terminals; the direction is not given.
    "BIH": [
        ("HRPLE", "med", ("coal", "iron-ore"), "discharge", "wikipedia", W + "Port_of_Plo%C4%8De",
         "Ploce: the Bulk Cargo Terminal 'handles coal, iron ore, pig iron, scrap iron, phosphates and cinder'; the port 'mostly serving Bosnia and Herzegovina'; opened in 1945 'handling imports of coal and cereal and exports of bauxite and timber' (history: the page gives no bauxite terminal today, so bauxite is not a row; an 'Alumina and Petroleum Coke Terminal' handles alumina, direction not given)"),
    ],
    "SWE": [
        ("SELLA", "baltic", ("ore",), "load", "wikipedia", W + "Lule%C3%A5",
         "Lulea: 'a transport hub in the region for ore, steel and freight, with trans-shipping between road, ship and rail'; 'in terms of bulk shipments, the Port of Lulea is one of the country's biggest ports'. The page says ore, not iron ore"),
    ],
    "DEU": [
        ("DEWVN", "nw-europe", ("coal",), "discharge", "wikipedia", W + "Wilhelmshaven",
         "Wilhelmshaven: 'jetties for crude oil and oil products, coal, and chemical products'; two coal-fired power stations in the energy hub"),
    ],
    "NLD": [
        ("NLRTM", "nw-europe", ("iron-ore", "coal"), "discharge", "wikipedia", W + "Europoort",
         "Europoort, the outer area of the Port of Rotterdam: 'bulk iron ore and coal handling'; the Port of Rotterdam page: the EECV quay took the iron-ore carrier Berge Stahl (direction not given; the Netherlands has no iron ore of its own)"),
    ],
    "EGY": [
        ("EGALY", "med", ("coal",), "discharge", "wikipedia", W + "Port_of_Alexandria",
         "Alexandria, Zone 4: 'used for handling containers, cement, coal, barge discharge, fertilizers, and general cargo' (the fertiliser and container families are on the row of food.py)"),
    ],
    "PAK": [
        ("PKBQM", "wc-india", ("coal", "iron-ore"), "discharge", "wikipedia", W + "Port_Qasim",
         "Port Qasim: 'a purpose-built specialised port facility ... for bulk handling of the massive imports of raw materials, including iron ore and coal, for steel production by the Steel Mill'; a Coal, Clinker and Cement Terminal is planned"),
    ],
    # ------------------------------------------------------------------ Russia (moved from build_lanes.RUS_PORTS)
    "RUS": [
        ("RUVYP", "russia-far-east", ("coal",), "load", "wikipedia", W + "Vostochny_Port",
         "Vostochny Port: the largest stevedoring firm 'specializes in coal handling with conveyor equipment'"),
        # No "fert" here, although the page names fertilisers among the terminals: the port has loaded them only since September 2025, and the trades drawn end in 2024 (the rule
        # rus-black-sea-fert of port_pages.py)
        ("RUTAM", "black-sea", ("coal",), "load", "wikipedia", W + "Port_of_Taman",
         "Port of Taman: terminals for oil products, LPG, ammonia, grain, coal, fertilisers, iron ore and containers"),
        ("RUULU", "baltic", ("coal",), "load", "wikipedia", W + "Ust-Luga",
         "Ust-Luga: 'the site of an important coal and fertiliser terminal'"),
        ("RUPRI", "baltic", ("crude",), "load", "wikipedia", W + "Primorsk,_Leningrad_Oblast",
         "Port of Primorsk: the largest Baltic Sea oil terminal, terminus of the Baltic Pipeline System; first in Russia for crude exports in 2006"),
        ("RUNVS", "black-sea", ("crude",), "load", "wikipedia", W + "Novorossiysk",
         "Novorossiysk: 'the busiest oil port in the Black Sea', terminus of the Caspian Pipeline Consortium pipeline"),
    ],
    # ------------------------------------------------------------------ two-ocean countries of Central America
    "GTM": [
        ("GTSTC", "cam-caribbean", ("box",), "both", "wikipedia", W + "Santo_Tom%C3%A1s_de_Castilla",
         "Santo Tomas de Castilla: the page's picture is captioned 'View of the city's container port'; the Puerto Barrios page says most modern cargo traffic moved there after the 1976 earthquake"),
        ("GTPRQ", "cam-pacific", ("box",), "both", "wikipedia", W + "Puerto_Quetzal",
         "Puerto Quetzal: 'Guatemala's largest Pacific Ocean port', important for cargo traffic"),
    ],
    "HND": [
        ("HNPCR", "cam-caribbean", ("box",), "both", "wikipedia", W + "Puerto_Cort%C3%A9s",
         "Puerto Cortes: 805,000 TEU in 2025 (container port on the Caribbean coast)"),
    ],
    "NIC": [
        ("NICIO", "cam-pacific", ("box",), "both", "wikipedia", W + "Corinto,_Nicaragua",
         "Corinto: Nicaragua's largest and only Pacific port; 'a container terminal and able to manage liquid, bulk, containers, cars' (no grain or fertiliser named)"),
    ],
    "PAN": [
        ("PAMIT", "cam-caribbean", ("box",), "both", "wikipedia", W + "Manzanillo_International_Terminal",
         "Manzanillo International Terminal (Colon): 'one of the largest container transshipment terminals in the region', Atlantic terminus of the Panama Canal Railway"),
        ("PABLB", "cam-pacific", ("box",), "both", "wikipedia", W + "Balboa,_Panama",
         "Balboa: Pacific side of the Panama Canal, 'an important transshipment container port'"),
    ],
}

# Cargoes for which the pages read name no port of the country (audit entries C-007, C-010, C-020): their port is published as "port not known", and the pages are listed so
# that nobody reads them again for it.
UNSOURCED = {
    "USA": "zinc, copper and lead concentrate exports: the zinc of Red Dog leaves from the DeLong Mountain Port on the Chukchi Sea (Wikipedia, Red Dog mine, read) but the page gives no coordinates of the port; no page was read for the copper and lead concentrate",
    "CAN": "potash by port: Canpotex ships the majority through Neptune Terminals, North Vancouver, and since 1997 also through Portland, Oregon (Wikipedia, Canpotex, read); Saint John's Barrack Point Potash Terminal (Wikipedia, Port of Saint John) is the one Atlantic terminal that a page names, and it was not added because the Pacific side would then lose its potash row",
    "MEX": "zinc and iron ore exports by the Gulf coast: the pages read name Manzanillo and Lazaro Cardenas, both on the Pacific (port yearbooks of the Secretaria de Marina)",
    "COL": "steel, soybean meal and fertiliser by the Caribbean coast: the pages read name Buenaventura, on the Pacific, for these cargoes (the sugar and the coffee, which leave the country, "
           "follow the rules col-sugar-port and col-coffee-ports)",
    "ZWE": "spodumene: the Reuters report cited by the lithium page (Kitco, 3 February 2026) says most of the concentrate is exported to China and names no port or corridor; no page read documents the corridor, so the transit row of Zimbabwe (Beira, a general row in gateways/energy.py) answers",
}

# ------------------------------------------------------------------ coast rules
# kind "sides": one port per group and side of the other end (Russia)
# kind "origin": a named port when the other end is in a set
# kind "basin": a zone chosen from the basin of the other end (sets of countries)
# kind "ocean": a zone chosen from the ocean of the other end's principal gateway (see ports.ocean_of)
# `two_ocean`: the country has a gateway on each ocean; two such countries trading together both take their
# Atlantic (Gulf and Caribbean) gateway, unless another rule has chosen the port of one of them: the other then
# takes its gateway on that ocean.
# `also` (kinds "basin" and "ocean"): ports of the other coast that are options too, by basin or by ocean of the other end (ports._also())

EAST_ASIA = {"CHN", "JPN", "KOR", "TWN", "PRK", "VNM", "PHL", "THA", "MYS", "IDN", "SGP", "HKG"}
MED_BLACK = {"TUR", "EGY", "ISR", "MAR", "GRC", "ITA", "ESP", "CYP", "LBN", "TUN", "DZA", "LBY", "BGR", "ROU", "HRV", "SVN", "SYR", "MLT", "GEO"}

# Russia exports from three coasts; the load port depends on where the cargo goes (rule moved from
# build_lanes.RUS_PORTS / gateway_pair). RUKOZ (Kozmino), RUNJK (Nakhodka) and RUTUA (Tuapse) have no row and no
# page: they are legacy choices of the rule, published as such (ports.basis_of). Wheat has no Far East port: the
# Vostochny page names coal only, so wheat follows the Novorossiysk grain row for every destination.
RUS_PORTS = {
    "coal": {"east": "RUVYP", "south": "RUTAM", "west": "RUULU"},
    "crude-oil": {"east": "RUKOZ", "south": "RUNVS", "west": "RUPRI"},
    "refined-products": {"east": "RUNJK", "south": "RUTUA", "west": "RUPRI"},
    "lng": {"east": "RUPRG", "south": "RUSAB", "west": "RUSAB"},
}

# Basins of the other end, for the Canadian rule
PACIFIC_ASIA = {"CHN", "JPN", "KOR", "PRK", "TWN", "HKG", "MAC", "VNM", "PHL", "THA", "MYS", "SGP", "IDN", "BRN", "KHM",
                "MNG", "AUS", "NZL", "PNG", "FJI"}
PACIFIC_AMERICAS = {"PER", "CHL", "ECU", "SLV"}
ATLANTIC_SIDE = {
    # Europe, the Mediterranean and the Black Sea
    "GBR", "IRL", "FRA", "ESP", "PRT", "BEL", "NLD", "DEU", "DNK", "NOR", "SWE", "FIN", "POL", "LTU", "LVA", "EST", "ISL",
    "ITA", "GRC", "MLT", "HRV", "SVN", "ALB", "MNE", "ROU", "BGR", "UKR", "GEO", "TUR", "CYP", "ISR", "LBN", "SYR",
    # Africa
    "MAR", "DZA", "TUN", "LBY", "EGY", "MRT", "SEN", "GMB", "GNB", "GIN", "SLE", "LBR", "CIV", "GHA", "TGO", "BEN",
    "NGA", "CMR", "GNQ", "GAB", "COG", "COD", "AGO", "NAM", "ZAF", "MOZ", "TZA", "KEN", "DJI", "SDN",
    # Atlantic coast of the Americas and the Caribbean
    "BRA", "ARG", "URY", "VEN", "GUY", "SUR", "TTO", "CUB", "DOM", "JAM", "HTI", "BHS", "BRB",
}

# Buyers of Saudi crude that are reached westbound through the Red Sea (rule sau-crude-red-sea): Europe (landlocked
# countries included, they are supplied through a sea port), the Mediterranean and the Black Sea, North Africa and the
# Atlantic side of the Americas. West, Southern and East Africa are not here: the EIA brief names none of them.
SAU_RED_SEA_BUYERS = {
    "GBR", "IRL", "FRA", "ESP", "PRT", "BEL", "NLD", "DEU", "DNK", "NOR", "SWE", "FIN", "POL", "LTU", "LVA", "EST", "ISL",
    "ITA", "GRC", "MLT", "HRV", "SVN", "ALB", "MNE", "ROU", "BGR", "UKR", "GEO", "TUR", "CYP", "ISR", "LBN", "SYR",
    "AUT", "CZE", "SVK", "HUN", "SRB", "BIH", "MKD", "CHE", "LUX", "BLR", "MDA",
    "MAR", "DZA", "TUN", "LBY", "EGY",
    "USA", "CAN", "MEX", "COL", "BRA", "ARG", "URY", "VEN", "GUY", "SUR", "TTO", "CUB", "DOM", "JAM", "HTI", "BHS", "BRB",
    "PAN", "CRI", "GTM", "HND", "NIC", "BLZ",
}


# France (FNCA, review GNC2.4): the Mediterranean buyers take the Mediterranean port (Fos), the buyers on the Atlantic, the North Sea and the
# Baltic and the Americas the Channel and Atlantic port (Rouen, La Pallice, Le Havre, Montoir); the others (Asia, the Gulf, East Africa, Oceania) and
# the countries that the page of Rouen names among its destinations (Morocco, Algeria) are left open (Spain is on the Mediterranean side: the atlas's port for
# its general cargo is Valencia, and its other ports are Algeciras for the fertilisers).
FRA_MED_SIDE = {"ITA", "ESP", "GRC", "MLT", "HRV", "SVN", "ALB", "MNE", "TUR", "CYP", "ISR", "LBN", "SYR", "EGY", "LBY", "TUN", "BGR", "ROU", "UKR", "GEO"}
FRA_ATLANTIC_SIDE = (ATLANTIC_SIDE - FRA_MED_SIDE - {"FRA", "MAR", "DZA", "ZAF", "MOZ", "TZA", "KEN", "DJI", "SDN"}) | {"USA", "CAN", "MEX", "COL", "PAN", "CRI", "GTM", "HND", "NIC", "BLZ"}
# Russian and Belarusian fertiliser loads in the Baltic (Ust-Luga is the port used before for the fertilisers of both); their general cargo is Novorossiysk, on the Black Sea
FRA_ATLANTIC_FERT = FRA_ATLANTIC_SIDE | {"RUS", "BLR"}
# Russia is on the Mediterranean side of the grain rule, not of the fertiliser rule above: its grain, oilseed and meal port in the atlas is
# Novorossiysk, on the Black Sea, as for Ukraine, Romania and Bulgaria, and from there France is reached through the Bosphorus and Fos is the
# nearest French port (1,817 nm to Fos, 3,469 nm to Rouen). FNCF, review GV6A.1.
FRA_GRAIN_MED_SIDE = FRA_MED_SIDE | {"RUS"}
# Exports of grain, oilseeds and meal: which of the two grain ports of the pages read is the principal one (FNCF, review GV6A.2). The Rouen page
# names eleven partners of the port in 2023: China, Morocco and Algeria as its main trading partners and, as "less common destinations", Mauritania,
# Mexico, Thailand, India, Colombia, Madagascar, the United States and South Africa (the page's tonnages are those of the whole port with each of
# the first three, not of grain). The partners of the Channel, the North Sea and the Baltic are nearer Rouen than La Pallice (Rouen is the port that
# the page calls the first European port for cereals). Every other partner that is not on the Mediterranean side takes La Pallice, the second French
# port for cereal exports, on the Atlantic coast. This is an Atlas assumption: no page gives the split between the two ports. The named set is
# tested before the basin of La Pallice, which holds the United States, Mexico and Colombia (the basins are read in the order written).
FRA_GRAIN_ROUEN_NAMED = {"CHN", "MAR", "DZA", "MRT", "MEX", "THA", "IND", "COL", "MDG", "USA", "ZAF"}
FRA_GRAIN_ROUEN_SEAS = {"GBR", "IRL", "BEL", "NLD", "DEU", "DNK", "NOR", "SWE", "FIN", "ISL", "POL", "LTU", "LVA", "EST"}
FRA_GRAIN_GROUPS = {"wheat", "barley", "corn", "sorghum", "rice", "pulses", "rapeseed", "soybeans", "sunflower-seed", "soymeal", "sunflower-meal", "rapeseed-meal"}


# Partners whose Black Sea ports reach Turkey's Black Sea port without crossing the Bosphorus (the rule tur-coast)
TUR_BLACK_SEA_SIDE = {"RUS", "UKR", "ROU", "BGR", "GEO", "MDA"}


class _Anyone:
    """Stands for every country in the `when_other_in` of a rule."""

    def __contains__(self, _):
        return True


class _Except:
    """Stands for every country but those of the sets given (a basin that is 'the rest')."""

    def __init__(self, *sets):
        self.out = set().union(*sets)

    def __contains__(self, c):
        return c not in self.out


COAST_RULES = [
    {
        "id": "rus-by-destination", "kind": "sides", "country": "RUS", "role": "load",
        "groups": {"coal", "crude-oil", "refined-products", "lng"},
        "sides": {"east": EAST_ASIA, "south": MED_BLACK}, "default_side": "west",
        "special": {("coal", "IND"): "east"},
        "open": {("crude-oil", "IND"): ["west", "south"]},
        "ports": RUS_PORTS,
        "reason": "Russia loads from three coasts. Cargo for East Asia leaves from the Far East, for the Mediterranean and the Black Sea from the Black Sea, for the rest from the Baltic; Indian coal is taken from the Far East. Russian crude for India is shipped from the Baltic and from the Black Sea and customs data do not say in what shares: both are options, the Baltic is principal",
        "src": "atlas", "url": None,
    },
    {
        # kind "sides" with no side set: every buyer takes the default side (Ras Tanura only), except the buyers of `open`,
        # which keep both load ports (ports.assign(): the first port is the principal, the other the option)
        "id": "sau-crude-red-sea", "kind": "sides", "country": "SAU", "role": "load", "groups": {"crude-oil"},
        "sides": {}, "default_side": "gulf",
        "open": {("crude-oil", c): ["gulf", "red-sea"] for c in sorted(SAU_RED_SEA_BUYERS)},
        "ports": {"crude-oil": {"gulf": "SARTA", "red-sea": "SAYNB"}},
        "reason": "Atlas assumption, from the EIA country brief on Saudi Arabia (public domain, "
                  "https://www.eia.gov/international/content/analysis/countries_long/Saudi_Arabia/). The brief says Saudi Arabia can "
                  "bypass the Strait of Hormuz and Bab el-Mandeb through its 5 million b/d East-West pipeline to the Red Sea, that the "
                  "proportion of its seaborne crude exports loaded at Yanbu 'reached a record 18% in the second quarter of 2024', and "
                  "that in early 2024 Saudi Aramco began exporting Arab Heavy from Yanbu, which is usually exported from the Gulf coast; "
                  "the brief's sources are titled 'Aramco Bypasses Houthi Threat With Yanbu Arab Heavy-To-Europe Shipments' and "
                  "'Saudi Red Sea Crude Exports To Europe Soar'. So in 2024 at least about four fifths of Saudi seaborne crude "
                  "loaded inside the Gulf. Rule: crude for the buyers that Yanbu reaches westbound through the Red Sea (Europe, the "
                  "Mediterranean, North Africa, the Atlantic side of the Americas) keeps both load options, Ras Tanura principal and "
                  "Yanbu the option; crude for every other buyer (Asia, Africa south and west of Suez, Oceania, the Pacific; Asia took "
                  "75% of Saudi crude exports in 2023, the brief says) loads at Ras Tanura only. In the atlas's 2024 pairs (CEPII BACI) "
                  "57.5 Mt of Saudi seaborne crude, 18.6%, falls on the westbound side and 251.7 Mt, 81.4%, on the other, so the "
                  "westbound tonnage that may load at Yanbu is of the order of the brief's 18% record and is a ceiling for the "
                  "annual Yanbu share. The brief gives no split by buyer: no weight is used and no pair is split between ports",
        "src": "atlas", "url": "https://www.eia.gov/international/content/analysis/countries_long/Saudi_Arabia/",
    },
    {
        "id": "chn-south-coal", "kind": "origin", "country": "CHN", "role": "discharge", "groups": {"coal"},
        "when_other_in": {"IDN", "PHL", "VNM", "MYS"}, "port": "CNHUA",
        "reason": "South-East Asian coal is discharged in South China (Guangdong and Guangxi), not in the north (rule moved from build_lanes.gateway_pair). The port is Guangzhou (Huangpu), whose page names coal among the products shipped through the port; the rule used Zhanjiang before, a port whose page names iron ore only",
        "src": "atlas", "url": None,
    },
    {
        # Before can-coast, which has no list of cargoes and sent the gas of Peru to Vancouver, where there is no import terminal.
        "id": "can-lng", "kind": "origin", "country": "CAN", "role": "discharge", "groups": {"lng"}, "when_other_in": PACIFIC_ASIA | PACIFIC_AMERICAS, "port": "CASJB",
        "reason": "Saint John, on the Atlantic, is the only LNG import terminal of Canada in the report of GIIGNL: the gas of the countries of the Pacific lands there too",
        "src": "atlas", "url": None,
    },
    {
        "id": "can-coast", "kind": "basin", "country": "CAN", "role": "both", "groups": None,
        "basins": {"pacific": PACIFIC_ASIA | PACIFIC_AMERICAS, "atlantic": ATLANTIC_SIDE},
        "zones": {"pacific": ["canada-west"], "atlantic": ["canada-east"]},
        "reason": "Canada has a Pacific and an Atlantic seaboard. Cargo for Asia, Oceania and the Pacific coast of the Americas uses the British Columbia gateways, cargo for Europe, Africa and the Atlantic side of the Americas the St Lawrence and Maritime gateways; other ends (India, the Gulf) are left open",
        "src": "atlas", "url": None, "two_ocean": True,
    },
    {
        # Exports of grain, oilseeds and meal (FNCF, review GV6A.2): the principal port is chosen by the partner and the other port is an option of every
        # partner (FNCH: no page says that a partner is served by one port only; a "ports" entry lists the principal port first). The Mediterranean basin has no ports: Fos, as in the next rule.
        "id": "fra-grain-ports", "kind": "basin", "country": "FRA", "role": "load", "groups": FRA_GRAIN_GROUPS,
        "basins": {"med": FRA_GRAIN_MED_SIDE, "rouen-named": FRA_GRAIN_ROUEN_NAMED, "rouen": FRA_GRAIN_ROUEN_SEAS, "la-pallice": FRA_ATLANTIC_SIDE,
                   "la-pallice-open": _Anyone()},
        "zones": {"med": ["med"]},
        "ports": {"rouen-named": ["FRURO", "FRLPE"], "rouen": ["FRURO", "FRLPE"], "la-pallice": ["FRLPE", "FRURO"], "la-pallice-open": ["FRLPE", "FRURO"]},
        "reason": "Atlas assumption: no page gives the split of French grain exports between Rouen and La Pallice, by partner or in total. The Rouen page "
                  "(French Wikipedia, 2023) names China, Morocco and Algeria as the main trading partners of the port, adds that in 2023 it also exported to "
                  "less common destinations such as Mauritania, Mexico, Thailand, India, Colombia, Madagascar, the United States and South Africa, and calls "
                  "Rouen the first European port for cereals; the La Rochelle page calls La Pallice the second French port for cereal exports. The page's "
                  "tonnages are those of the whole port with each partner, not of grain. So the principal port is Rouen for the eleven partners that the "
                  "page names and for the partners of the Channel, the North Sea and the Baltic (the United Kingdom, Ireland, Belgium, the Netherlands, "
                  "Germany, the Nordic and Baltic countries, Poland), and La Pallice for every other partner on the Atlantic side or left open (the Atlantic "
                  "coast of Europe, the rest of Africa outside the Mediterranean, the Americas, the Middle East, the rest of Asia and Oceania). Since no page says that a partner is "
                  "served by one port only, the other port is an option of every one of these partners: a lane page prints both distances and says "
                  "that no source gives the split. The Mediterranean and Black Sea partners, Russia included, take Fos",
        "src": "atlas", "url": None,
    },
    {
        "id": "fra-coast-grain", "kind": "basin", "country": "FRA", "role": "both", "groups": None, "segments": {"grain"},
        "basins": {"med": FRA_GRAIN_MED_SIDE, "atlantic": FRA_ATLANTIC_SIDE},
        "zones": {"med": ["med"], "atlantic": ["nw-europe"]},
        "reason": "France has a Mediterranean seaboard and a Channel and Atlantic one. Grain, oilseeds and meal to and from the Mediterranean and the Black "
                  "Sea (Italy, Spain, Greece, Turkey, Egypt, Romania, Russia, whose grain port is Novorossiysk, and the others of the rule) use the "
                  "Mediterranean port (Fos, the general port of the country); to and from the countries of the Atlantic, the North Sea and the Baltic and the "
                  "Americas the Channel and Atlantic ports named by pages (Rouen, La Pallice, Montoir). Portugal is on the Atlantic side. The other partners "
                  "(Asia, the Gulf, Morocco, Algeria, the rest of Africa, Oceania) are left open: the principal grain port answers and the other is an "
                  "option. Exports are decided one step earlier, by the rule fra-grain-ports; this rule keeps the imports and the groups of the segment "
                  "that the rule fra-grain-ports does not name (sugar)",
        "src": "atlas", "url": None,
    },
    {
        "id": "fra-coast", "kind": "basin", "country": "FRA", "role": "both", "groups": None, "segments": {"vegoil", "fert"},
        "basins": {"med": FRA_MED_SIDE, "atlantic": FRA_ATLANTIC_FERT, "rest": _Anyone()},
        "zones": {"med": ["med"], "atlantic": ["nw-europe"], "rest": ["med"]},
        "reason": "France has a Mediterranean seaboard and a Channel and Atlantic one, and the pages read name no port for vegetable oils, dry fertiliser "
                  "or general cargo, so the general ports of the country answer: Le Havre for the countries of the Atlantic, the North Sea and the Baltic "
                  "and the Americas, Fos for the Mediterranean and the Black Sea and for every other partner (Asia, the Gulf, Africa, Oceania), which "
                  "reach France through Suez or Gibraltar. Ammonia, which a page names at Montoir, takes that port on the Atlantic side",
        "src": "atlas", "url": None,
    },
    {
        "id": "fra-coast-box", "kind": "basin", "country": "FRA", "role": "both", "groups": None, "segments": {"box"},
        "basins": {"med": FRA_MED_SIDE, "atlantic": FRA_ATLANTIC_SIDE, "rest": _Anyone()},
        "zones": {"med": ["med"], "atlantic": ["nw-europe"], "rest": ["med"]},
        "reason": "France has a Mediterranean seaboard and a Channel and Atlantic one: general cargo (steel, aluminium, scrap, metals and the like, "
                  "which the atlas moves through the general port of a country) takes Le Havre for the countries of the Atlantic, the North Sea "
                  "and the Baltic and the Americas, and Fos for the Mediterranean and the Black Sea, Russia (whose general port is Novorossiysk) and every other "
                  "partner (Asia, the Gulf, Africa, Oceania), which reach France through Suez or Gibraltar",
        "src": "atlas", "url": None,
    },
    {
        # Exports only: the page of Lavera says that the refinery ships its products by water, and no page read names a Mediterranean port for the imports.
        "id": "fra-products-coast", "kind": "basin", "country": "FRA", "role": "load", "groups": {"refined-products"},
        "basins": {"med": FRA_MED_SIDE, "rest": _Anyone()}, "ports": {"med": ["FRLAV", "FRLEH"], "rest": ["FRLEH", "FRLAV"]}, "zones": {},
        "reason": "France ships refined products from Le Havre and from Lavera, near Fos, and no page gives the split: Lavera is the principal port for the countries of the "
                  "Mediterranean and the Black Sea, Le Havre for the others, and the other port is the option",
        "src": "atlas", "url": None,
    },
    {
        "id": "esp-products-coast", "kind": "basin", "country": "ESP", "role": "discharge", "groups": {"refined-products"},
        "basins": {"atlantic": FRA_ATLANTIC_FERT, "rest": _Anyone()}, "ports": {"atlantic": ["ESBIO", "ESBCN"], "rest": ["ESBCN", "ESBIO"]}, "zones": {},
        "reason": "Spain has an Atlantic and a Mediterranean seaboard, and the port statistics read name Bilbao and Barcelona for the refined products landed: Bilbao is the "
                  "principal port for the countries of the Atlantic, the North Sea, the Baltic and the Americas, Barcelona for the others, and the other port is the option",
        "src": "atlas", "url": None,
    },
    {
        "id": "fra-alumina-coast", "kind": "basin", "country": "FRA", "role": "discharge", "groups": {"alumina"},
        "basins": {"med": FRA_MED_SIDE - {"ESP"}, "rest": _Anyone()}, "ports": {"med": ["FRFOS", "FRDKK"], "rest": ["FRDKK", "FRFOS"]}, "zones": {},
        "reason": "The pages read name Dunkirk, where the smelter imports 550,000 tonnes a year, and Fos: Fos is the principal port for the countries of the Mediterranean and "
                  "the Black Sea, Dunkirk for the others, and the other port is the option",
        "src": "atlas", "url": None,
    },
    {
        "id": "tur-coast", "kind": "basin", "country": "TUR", "role": "both", "groups": {"ferrous-scrap", "pig-iron", "dri"},
        "basins": {"black-sea": TUR_BLACK_SEA_SIDE, "med": _Anyone()},
        "zones": {"black-sea": ["black-sea"]},
        # FNCF, review GV6A.4: the Erdemir page names two steel works, not where scrap lands, and the Aegean and Marmara coasts had no port: Izmir (the
        # general row of the country) is the second option of the Mediterranean basin, so that no source is claimed for the split between the two
        "ports": {"med": ["TRISK", "TRIZM"]},
        "reason": "Turkey's steel works are on the Black Sea (Eregli) and on the Mediterranean (Iskenderun). Cargo to and from the countries of the Black "
                  "Sea takes the Black Sea port; every other partner reaches Turkey through the Bosphorus or the Dardanelles only by a detour, so it "
                  "takes the Mediterranean port (Iskenderun, the principal one, and Izmir, the general port of the country on the Aegean). The Erdemir page "
                  "names the steel works, not the cargo or where scrap lands, so the split between the two Mediterranean ports is not known: both are options",
        "src": "atlas", "url": None,
    },
    {
        "id": "sau-dry-cargo", "kind": "ocean", "country": "SAU", "role": "discharge",
        "segments": {"grain", "fert", "vegoil", "box"},
        "zones": {"atlantic": ["red-sea"], "pacific": ["meg"]},
        "reason": "Saudi Arabia has a Red Sea and a Gulf seaboard. Dry cargo from west of Suez (Europe, the Mediterranean, the Americas) uses the Red Sea gateway, the rest the Gulf gateway. Imports only: the rows are import gateways, and the rule would otherwise move fertiliser exports from the Gulf to the Red Sea general-cargo port",
        "src": "atlas", "url": None,
    },
    {
        "id": "mex-ocean", "kind": "ocean", "country": "MEX", "role": "both", "groups": None, "two_ocean": True,
        "zones": {"atlantic": ["mexico-gulf"], "pacific": ["mexico-pacific"]},
        "reason": "Mexico has a Gulf and a Pacific seaboard: the gateway is on the ocean of the other end",
        "src": "atlas", "url": None,
    },
    {
        # before col-ocean, which answers for every other cargo: corn, soybeans and soybean meal from the Atlantic side land on both coasts
        "id": "col-grain-ocean", "kind": "ocean", "country": "COL", "role": "discharge", "groups": {"corn", "soybeans", "soymeal"}, "two_ocean": True,
        "zones": {"atlantic": ["caribbean"], "pacific": ["wcsa"]}, "also": {"atlantic": ["COBUN"]},
        "reason": "The page read puts about 30% of the corn, soybeans and soybean meal that Colombia imports at Buenaventura, on the Pacific, and does not say where they come from (the president "
                  "of the poultry growers' association, Blu Radio, 23 February 2026); the port statistics name Santa Marta, on the Caribbean, for corn and soybeans. The gateway is on the "
                  "ocean of the other end, and Buenaventura is an option of the sellers of the Atlantic side too, whose cargo then crosses Panama",
        "src": "atlas", "url": "https://www.bluradio.com/regiones/pacifico/buenaventura-pierde-competitividad-y-pone-en-riesgo-el-25-del-pollo-y-huevo-del-pais-rg10",
    },
    {
        "id": "col-ocean", "kind": "ocean", "country": "COL", "role": "both", "groups": None, "two_ocean": True,
        "zones": {"atlantic": ["caribbean"], "pacific": ["wcsa"]},
        "reason": "Colombia has a Caribbean and a Pacific seaboard: the gateway is on the ocean of the other end",
        "src": "atlas", "url": None,
    },
] + [
    {
        "id": "cam-ocean-" + iso.lower(), "kind": "ocean", "country": iso, "role": "both", "groups": None, "two_ocean": True,
        "zones": {"atlantic": ["cam-caribbean"], "pacific": ["cam-pacific"]},
        "reason": "The countries of the Central American isthmus have a Caribbean and a Pacific port: the gateway is on the ocean of the other end, so that a US Gulf cargo does not cross Panama to reach the Pacific port of the same country",
        "src": "atlas", "url": None,
    }
    for iso in ("GTM", "HND", "NIC", "CRI", "PAN")
]
