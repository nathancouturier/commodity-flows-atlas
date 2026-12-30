"""Gateways read in December 2026 for the ends that had no page: the port named by a page for a cargo, so that the lane, the finder and the country
pages can show its source. An end that no page names a port for is "Port not known" (ports.UNKNOWN_NAME): the point nearest to the centre of a country
is only where its line is drawn.

Plain data, no import of the other pipeline modules, as energy.py. G = {iso3: [row, ...]}, a row being the tuple
    (port code, freight zone, (cargo families or groups), role, source id, page read, note, month the page was read)
A row that names a group ("sulphur") comes before one that names its segment ("fert"); the first row of a country for a group and role is its principal
gateway, the others are options. Every fact of the first part of the table (the countries of the audit of release 19) was read twice, the second time by a
reader who had not seen the first answer; the note says what the page says, in English, with the year of the page or of its figures.

COAST_RULES and MANUAL_EXTRA as in coasts.py. RENAME: display names of points that the searoute list spells badly.
"""

READ = "2026-12"
W = "https://en.wikipedia.org/wiki/"
ANP = "https://www.anp.org.ma/fra/Statistiques/Tableau%20de%20Bord%20Activite%CC%81%20Portuaire%20-%20Fin%20De%CC%81cembre%202025.pdf"
GHA = "https://ghanaports.gov.gh/page/index/17/2DQVY8WD/General-Information"
MUNDO = "https://mundomaritimo.cl/noticias/peru-resiliencia-y-desafios-de-un-proveedor-estrategico-de-graneles-minerales-clave"
NENERGY = "https://www.nationalenergy.tt/Portals/0/Documents/AnnualReports/2021_Annual_Report-Final.pdf"
DJENDJEN = "https://djendjen-port.dz/wp-content/uploads/2026/04/EPDjenDjenStat2025.pdf"
BEJAIA = "https://maghrebemergent.news/fr/port-de-bejaia-hausse-historique-des-exportations-hors-hydrocarbures/"
ORAN = "https://algerie-eco.com/2024/11/20/port-doran-plus-de-8-millions-de-tonnes-de-marchandises-traitees-en-9-mois/"
TANKERS = ("https://algerie-eco.com/2026/11/18/"
           "algerie-sept-navires-transportant-du-petrole-et-des-produits-petroliers-en-route-vers-quatre-marches-asiatiques/")
HYDRO = "https://www.hydro.com/en/global/media/news/2026/hydro-cuts-shipping-emissions-by-up-to-35-percent-on-key-european-route"

# Ports that the searoute list lacks or misplaces, with the coordinates of the page or port list that was read.
MANUAL_EXTRA = {
    "EGSGA": ("Safaga", "EGY", 33.9506, 26.7453),
    "DZBHA": ("Bethioua", "DZA", -0.1943, 35.8091),
    "NOKAR": ("Karsto", "NOR", 5.5167, 59.2667),
    "NOKVD": ("Kvinesdal", "NOR", 6.8833, 58.2833),
    "PHMAU": ("Mauban", "PHL", 121.7444, 14.1892),
    "PHSMR": ("Semirara Island", "PHL", 121.3667, 12.0597),
}

RENAME = {
    "BRRIO": "Rio de Janeiro",       # searoute: "Rio De Jan Eiro"
    "GTSTC": "Santo Tomas de Castilla",  # searoute: "Santo Tomas De Santo", the second of its two entries for the code
    "NOHVI": "Havik (Karmoy)",       # searoute: "Haavik"
    "NOHRY": "Heroya (Porsgrunn)",
    "PHMVS": "Mariveles",
    "PHLIM": "Limay",
    "AUDRW": "Darwin",               # searoute: "Darwin (Nt)"
}

G = {
    # ------------------------------------------------------------------ Africa
    "MAR": [
        ("MAJFL", "morocco", ("sulphur",), "discharge", "port-authorities", ANP,
         "Agence nationale des ports, dashboard of the year 2025: 5,211,669 t of sulphur landed at Jorf Lasfar and 1,484,904 t at Safi, the only two ports", READ),
        ("MASFI", "morocco", ("sulphur",), "discharge", "port-authorities", ANP, "The same table: Safi, 22% of the sulphur of 2025", READ),
        ("MAJFL", "morocco", ("ammonia",), "discharge", "port-authorities", ANP,
         "The same dashboard: 1,743,395 t of ammonia landed in 2025, all at Jorf Lasfar (Safi has no ammonia line)", READ),
        ("MAJFL", "morocco", ("phosphoric-acid",), "load", "port-authorities", ANP,
         "The same dashboard, exports of 2025: 1,472,186 t of phosphoric acid from Jorf Lasfar and 1,331,500 t from Safi", READ),
        ("MASFI", "morocco", ("phosphoric-acid",), "load", "port-authorities", ANP, "The same table: Safi, 47.5% of the exports of 2025", READ),
    ],
    "GHA": [
        ("GHTKD", "waf", ("manganese", "bauxite"), "load", "port-authorities", GHA,
         "Ghana Ports and Harbours Authority, Port of Takoradi: 'Major export commodities handled: Manganese, Bauxite and Cocoa' (figures of 2025 on the page)", READ),
    ],
    "EGY": [
        ("EGSGA", "red-sea", ("phosphate-rock",), "load", "trade-press", "https://alborsaanews.com/2026/07/05/1978002",
         "Al Borsa, 5 July 2026: a ship left Safaga with about 54,000 t of phosphate rock for India", READ),
        ("EGHAM", "red-sea", ("phosphate-rock",), "load", "trade-press", "https://alborsaanews.com/2024/01/27/1760126",
         "Al Borsa, 27 January 2024: the port of Hamrawein exported 775,000 t of phosphate in 2023", READ),
        ("EGADA", "red-sea", ("phosphate-rock",), "load", "trade-press",
         "https://www.crugroup.com/en/communities/thought-leadership/2017/egypt-looks-to-capitalise-on-its-low-phosphate-rock-cost-base/",
         "CRU, 2017: most of Abu Tartour's rock is shipped 'from the port of Adabiya on the Red Sea to Asia', small volumes from Damietta to Europe", READ),
    ],
    "DZA": [
        ("DZBJA", "med", ("wheat", "corn", "soybeans"), "discharge", "trade-press", BEJAIA,
         "Maghreb Emergent, 6 December 2025, from the port's bulletin: 4,011,643 t of wheat, maize and soybeans landed from January to October 2025", READ),
        ("DZORN", "med", ("wheat", "corn", "barley"), "discharge", "trade-press", ORAN,
         "Algerie Eco, 20 November 2024: 2,518,798 t of cereals 'of all kinds' landed at Oran in nine months of 2024, the first import of the port", READ),
        ("DZDJE", "med", ("wheat", "corn", "barley", "soybeans"), "discharge", "port-authorities", DJENDJEN,
         "Port company of Djen Djen, 2025: 1,361,746 t of wheat, barley, soybeans and maize landed", READ),
        ("DZBJA", "med", ("sugar",), "discharge", "trade-press", "https://algerie-eco.com/2019/11/03/port-de-bejaia-contre-courant-crise/",
         "Algerie Eco, 3 November 2019: bulk sugar among the solid bulks imported at Bejaia, where the refinery of Cevital stands", READ),
        ("DZDJE", "med", ("iron-ore",), "discharge", "port-authorities", DJENDJEN,
         "Port company of Djen Djen: 3,309,918 t of iron ore pellets landed in 2025, for the steelworks of Bellara", READ),
        ("DZBHA", "med", ("iron-ore",), "discharge", "trade-press",
         "https://algerie-eco.com/2022/02/17/quai-mineralier-bethioua-24-millions-tonnes-minerai-fer-traite-2021/",
         "Algerie Eco, 17 February 2022: 35 ships with 2.4 million t of imported iron ore at the new ore berth of Bethioua in 2021", READ),
        ("DZDJE", "med", ("steel",), "discharge", "port-authorities", DJENDJEN,
         "Port company of Djen Djen, 2025: steel coils 915,038 t, pipes 159,083 t, sections and plate landed", READ),
        ("DZBHA", "med", ("urea", "ammonia"), "load", "trade-press",
         "https://ukragroconsult.com/en/news/algeria-strengthens-position-in-eu-nitrogen-fertilizer-market-amid-european-plant-shutdowns/",
         "UkrAgroConsult, 23 November 2026: Sorfert has 'two dedicated export berths at the ports of Arzew and Bethioua' and pipes its ammonia to the terminal", READ),
        ("DZAAE", "med", ("ammonia",), "load", "trade-press",
         "https://algerie-eco.com/2021/03/17/annaba-fertial-exporte-15-000-tonnes-dammoniac-vers-leurope/",
         "Algerie Eco, 17 March 2021: Fertial exported 15,000 t of ammonia from the port of Annaba", READ),
        ("DZAAE", "med", ("phosphate-rock",), "load", "trade-press", "https://leprovincial.dz/port-dannaba-60-000-tonnes-de-phosphate-exportees/",
         "Le Provincial, 11 May 2022: phosphate of Djebel Onk exported through the port of Annaba", READ),
        ("DZDJE", "med", ("dri",), "load", "trade-press",
         "https://algerie-eco.com/2026/11/06/port-de-djen-djen-exportation-de-50-000-tonnes-de-fer-a-reduction-directe-vers-lallemagne/",
         "Algerie Eco, 6 November 2026: 50,000 t of cold direct-reduced iron shipped from Djen Djen to Germany", READ),
        ("DZORN", "med", ("steel",), "load", "trade-press",
         "https://algerie-eco.com/2024/01/18/port-doran-plus-de-10-millions-de-tonnes-de-marchandises-traitees-en-2023/",
         "Algerie Eco, 18 January 2024: 489,276 t of ferrous metals exported through Oran in 2023", READ),
        ("DZMOS", "med", ("steel",), "load", "trade-press",
         "https://algerie-eco.com/2022/12/03/port-de-mostaganem-les-exportations-hors-hydrocarbures-depassent-les-300-000-tonnes/",
         "Algerie Eco, 3 December 2022: 228,000 t of steel products exported through Mostaganem from January to October 2022", READ),
        ("DZDJE", "med", ("steel",), "load", "port-authorities", DJENDJEN,
         "Port company of Djen Djen, 2025: wire rod 84,843 t, billets 54,803 t and rebar 28,721 t shipped", READ),
        ("DZAZW", "med", ("crude-oil",), "load", "trade-press", TANKERS,
         "Algerie Eco, 18 November 2026: a tanker of 159,812 dwt left Arzew on 23 October 2026 with crude oil for South Korea", READ),
        ("DZSKI", "med", ("crude-oil",), "load", "trade-press", TANKERS, "The same article: a tanker of 113,613 dwt left Skikda on 5 November 2026 with crude oil for Japan", READ),
        ("DZSKI", "med", ("refined-products",), "load", "trade-press", TANKERS,
         "The same article: ships with crude oil and petroleum products left Skikda and Arzew for Asia. Skikda has the largest refinery of the country (355,000 barrels a day, EIA)", READ),
        ("DZAZW", "med", ("refined-products",), "load", "trade-press", TANKERS, "The same article: Arzew, whose refinery makes 81,000 barrels a day (EIA)", READ),
        ("DZAZW", "med", ("lpg",), "load", "trade-press",
         "https://algerie-eco.com/2022/01/27/gaz-butane-et-propane-naftal-compte-construire-un-pipeline-reliant-arzew-a-alger/",
         "Algerie Eco, 27 January 2022: Algiers gets its butane and propane 'by ships from Arzew' (a home trade: the page does not speak of exports)", READ),
    ],
    # ------------------------------------------------------------------ Americas
    "PER": [
        ("PEPUB", "wcsa", ("phosphate-rock",), "load", "trade-press", MUNDO,
         "MundoMaritimo, 6 October 2025: Peru's phosphates leave 'almost exclusively' from Bayovar (the terminal of Miski Mayo)", READ),
    ],
    "BRA": [
        # the order is that of the customs statistics of the ministry (Comex Stat, HS 7201, 2025), read twice: Rio de Janeiro, Vitoria, then Itaqui
        ("BRRIO", "ecsa", ("pig-iron",), "load", "trade-press", "https://diariodocomercio.com.br/economia/ferro-gusa-minas-gerais/",
         "Diario do Comercio, 20 August 2026: the mills of Minas Gerais export pig iron through Rio de Janeiro and the terminals of Espirito Santo", READ),
        ("BRVIX", "ecsa", ("pig-iron",), "load", "trade-press", "https://diariodocomercio.com.br/economia/ferro-gusa-minas-gerais/",
         "The same article: a rail flow takes the pig iron of Minas Gerais to the port complex of Vitoria", READ),
        ("BRITQ", "ecsa", ("pig-iron",), "load", "trade-press", "https://www.findaport.com/port-of-itaqui",
         "Findaport: Itaqui has 'specialised facilities for the export of solid bulk (mainly soybeans, corn, pig iron and manganese)'", READ),
    ],
    "TTO": [
        ("TTPTS", "caribbean", ("ammonia", "urea"), "load", "operator-reports", NENERGY,
         "National Energy, annual report 2021: its piers at Point Lisas export 'petrochemicals (methanol, ammonia, urea) and steel products'", READ),
        ("TTPTS", "caribbean", ("dri",), "load", "operator-reports", NENERGY,
         "The same report: 101,316 t of direct-reduced iron shipped over Savonetta Pier 4, Point Lisas, in 2021", READ),
        ("TTPTS", "caribbean", ("iron-ore",), "discharge", "operator-reports", NENERGY,
         "The same report: the piers of Point Lisas are used in the 'loading and discharging of iron ore'", READ),
    ],
    # ------------------------------------------------------------------ Asia and Oceania
    "PHL": [
        ("PHMVS", "sea", ("coal",), "discharge", "trade-press", "https://cyprusshippingnews.com/2025/09/23/indonesian-coal-flows-gradually-rebound/",
         "Cyprus Shipping News, 23 September 2025: Indonesian coal 'discharging at Sual, Limay, Pagbilao, Mariveles, and Davao'. Mariveles took the most in 2025 "
         "(3,479,271 t of mineral fuels in the import tables of the Philippine Ports Authority)", READ),
        ("PHMSC", "sea", ("coal",), "discharge", "public-agencies", "https://disclosures.ifc.org/project-detail/ESRS/26405/masinloc-power-partners-co---ltd",
         "International Finance Corporation: coal from Australia, China and Indonesia 'is received at an offshore jetty' of the power station of Masinloc", READ),
        ("PHMAU", "sea", ("coal",), "discharge", "trade-press", "https://bruks-siwertell.com/cases/ship-unloader-philippines-2",
         "Bruks Siwertell: two ship unloaders for the coal of the power stations of Mauban (Quezon)", READ),
        ("PHSMR", "sea", ("coal",), "load", "trade-press", "https://ports.marinelink.com/ports/port/semirara",
         "MarineLink: the port of Semirara serves the mine, 'facilitating the export of coal'", READ),
    ],
    "AUS": [
        ("AUMIB", "n-australia", ("manganese",), "load", "trade-press", "https://miningdataonline.com/property/337/GEMCO-Mine.aspx",
         "Mining Data Online: the ore of GEMCO goes 'to the Milner Bay port facility for shipping' (Groote Eylandt)", READ),
        ("AUPHE", "w-australia", ("manganese",), "load", "trade-press",
         "https://www.steelorbis.com/steel-news/latest-news/manganese-ore-shipments-via-port-hedland-down-155-percent-in-november-2026-from-october-1497706.htm",
         "SteelOrbis, December 2026: 92,000 t of manganese ore shipped from Port Hedland in November 2026", READ),
        ("AUDRW", "n-australia", ("lpg",), "load", "operator-reports", "https://www.inpex.com.au/projects/ichthys-lng/",
         "INPEX: the plant of Ichthys at Bladin Point near Darwin produces up to 1.65 million t of LPG a year for export", READ),
        ("AUHAS", "e-australia", ("lpg",), "load", "public-agencies",
         "https://www.vic.gov.au/sites/default/files/2023-09/Port-of-Hastings-2018-Port-Development-Strategy_0.pdf",
         "Port of Hastings, development strategy of 2018: the jetty of Long Island Point is 'used by Esso for export of LPG and crude oil'", READ),
        ("AUDAM", "w-australia", ("lpg",), "load", "trade-press", "https://aecom.com/projects/karratha-gas-plant-life-extension-project-lpg-jetty/",
         "AECOM: the 'liquid petroleum gas export jetty at the Karratha Gas Plant ... near Dampier'", READ),
    ],
    # ------------------------------------------------------------------ Europe
    "NOR": [
        ("NOSUN", "nw-europe", ("alumina",), "discharge", "public-agencies", "https://nsia.no/Marine/Published-reports/2010-01-eng",
         "Norwegian Safety Investigation Authority, report 2010/01: a ship with 35,700.8 t of aluminium oxide for the quay of Hydro at Sunndalsora", READ),
        ("NOHVI", "nw-europe", ("alumina",), "discharge", "public-agencies",
         "https://www.kystverket.no/globalassets/los-og-farledsbevis/lokale-begrensinger/rogaland/lokale-anbefalinger-rogaland.pdf",
         "Norwegian Coastal Administration: a pilot boarding point 'for oxide ships to Havik', the quay of the smelter of Karmoy", READ),
        ("NOSUN", "nw-europe", ("aluminium",), "load", "operator-reports", HYDRO,
         "Hydro, 16 April 2026: its ships carry the products of the plants of Sunndal, Hoyanger, Karmoy, Husnes and Ardal to European markets", READ),
        ("NOMJF", "nw-europe", ("aluminium",), "load", "trade-press",
         "https://en.highnorthnews.com/business/a-little-piece-of-usa-in-mosjoen-aluminum-town-in-norway/225510",
         "High North News: Alcoa 'ships its aluminum products from the port of Mosjoen and southwards to Rotterdam'", READ),
        ("NOHVI", "nw-europe", ("aluminium",), "load", "operator-reports", HYDRO, "The same page of Hydro: the plant of Karmoy, whose quay is Havik", READ),
        ("NOHRY", "nw-europe", ("npk",), "load", "operator-reports", "https://www.yara.no/om-yara/yara-i-norge/yara-porsgrunn/",
         "Yara: 2,115,000 t of NPK a year made at Heroya, about 75% of the output sold overseas", READ),
        ("NOGLO", "nw-europe", ("ammonia",), "discharge", "operator-reports", "https://www.yara.no/om-yara/yara-i-norge/yara-glomfjord/",
         "Yara: the fertiliser plant of Glomfjord has its own harbour to unload ammonia, kept in a cave of 40,000 t", READ),
        ("NOGLO", "nw-europe", ("npk",), "load", "operator-reports", "https://www.yara.no/om-yara/yara-i-norge/yara-glomfjord/",
         "Yara: the plant of Glomfjord (620,000 t of NPK a year) has its own harbour to load its products in bulk and packed", READ),
        ("NOSAU", "nw-europe", ("manganese",), "discharge", "trade-press", "https://shipnext.com/port/sauda-nosau-nor",
         "ShipNext: Sauda's 'main export is ferro-manganese, while its primary imports include manganese'; the plant of Eramet stands on the quay", READ),
        ("NOSAU", "nw-europe", ("ferro-manganese",), "load", "trade-press", "https://shipnext.com/port/sauda-nosau-nor",
         "The same page: ferro-manganese is the main export of Sauda", READ),
        ("NOKVD", "nw-europe", ("silico-manganese",), "load", "trade-press", "https://shipnext.com/port/kvinesdal-nokvd-nor",
         "ShipNext: silicon-manganese among the exports of Kvinesdal, the quay of another plant of Eramet", READ),
        ("NOKAR", "nw-europe", ("lpg",), "load", "operator-reports", "https://gassco.eu/prosessanlegg/karsto/",
         "Gassco: Karsto is 'one of the world's largest producers of LPG', carried from the plant by ship to customers all over the world", READ),
        ("NOMON", "nw-europe", ("lpg",), "load", "trade-press", "https://www.opis.com/resources/energy-market-news-from-opis/north-sea-lpg-exports-q2-high/",
         "OPIS, 14 July 2026: the LPG of Kollsnes is 'typically exported from Equinor's Mongstad terminal'; Karsto is the main LPG terminal of Norway", READ),
    ],
}

AINSOKHNA = "https://airfreight.news/articles/full/now-egypt-emerges-as-major-supplier-of-fuel-oil-to-saudi-arabia"
COAST_RULES = [
    # The trade in oil products between Egypt and Saudi Arabia stays in the Red Sea (audit of release 19). `rows` are the pages read for these two partners: they
    # do not make the port a gateway of the country's trade with the others.
    {
        "id": "egy-sau-products", "kind": "origin", "country": "EGY", "role": "both", "groups": {"refined-products"}, "when_other_in": {"SAU"}, "port": "EGSOK",
        "rows": [
            ("EGSOK", "red-sea", ("refined-products",), "load", "trade-press", AINSOKHNA,
             "Bloomberg, 29 June 2022: fuel oil is stored at the 'Red Sea terminal of Ain Sukhna' and 'shipped across the sea to multiple ports in western Saudi "
             "Arabia'", READ),
            ("EGSOK", "red-sea", ("refined-products",), "discharge", "trade-press", "https://egyptoil-gas.com/news/egypt-and-saudi-aramco-to-discuss-shipments/",
             "Egypt Oil & Gas, 2017: two diesel cargoes of Saudi Aramco arrived at the ports of Suez and Ain Sokhna", READ),
        ],
        "reason": "The pages read show the products between Egypt and Saudi Arabia at Ain Sokhna, on the Red Sea, in both directions",
        "src": "atlas", "url": None,
    },
    {
        "id": "sau-egy-products-load", "kind": "origin", "country": "SAU", "role": "load", "groups": {"refined-products"}, "when_other_in": {"EGY"}, "port": "SAYNB",
        "rows": [
            ("SAYNB", "red-sea", ("refined-products",), "load", "trade-press", "https://attaqa.net/?p=509973",
             "Attaqa, 24 June 2025, after Argus: the kingdom supplies Cairo with diesel through the ports of Yanbu and Jizan", READ),
        ],
        "reason": "The page read names Yanbu, then Jizan, for the Saudi products that go to Egypt",
        "src": "atlas", "url": None,
    },
    {
        "id": "sau-egy-products-discharge", "kind": "origin", "country": "SAU", "role": "discharge", "groups": {"refined-products"}, "when_other_in": {"EGY"}, "port": "SAJED",
        "rows": [
            ("SAJED", "red-sea", ("refined-products",), "discharge", "trade-press",
             "https://www.arabnews.com/business/saudi-arabias-june-fuel-oil-imports-increase-60-annually-as-supply-rises-2151521",
             "Arab News, 2022: oil shipped to Aramco's storage at Ain El-Sokhna is then sent to Saudi Arabia's 'Dammam and Jeddah ports'; Jeddah is the one on the "
             "Red Sea", READ),
        ],
        "reason": "The page read names Jeddah for the products that come from Ain Sokhna",
        "src": "atlas", "url": None,
    },
]
