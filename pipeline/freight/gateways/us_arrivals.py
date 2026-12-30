"""The port of arrival behind each customs port of the United States' imports.

The Census Bureau publishes the imports of 2024 by customs port of unlading and country of origin (data/freight/port-split/usa-discharge.json, written by
build_port_arrivals.py). A trade into the United States ends in the customs district that received the most of that cargo from that seller, and in the two largest
when none has half; in the district, at the customs port that received the most (ports.measured_arrivals(); METHODOLOGY section 3, "The port of arrival of a
United States import"). No page is needed to choose the port: the file names it. This table only says which point of the atlas stands for each customs port.

ARRIVAL_PORTS = {customs port of Schedule D, or (customs port, cargo group): (port code, freight zone or None)}

A customs port is an area with several harbours, not a berth: the point is the port of that name, except where a line below says otherwise. A point that serves one cargo alone,
an oil terminal, is written with that cargo, so that no other cargo of the customs port lands there (ports.arrival_port()). A customs port that a trade needs and that this table
lacks for its cargo stops build_port_arrivals.py, which prints it: add it here.

The points of MANUAL_EXTRA come from the Coast Pilot of the National Oceanic and Atmospheric Administration, editions of 27 December 2026, and from the dock records of the US
Army Corps of Engineers (DOCKS below), all read on 30 December 2026:
- New Haven: the Tomlinson Bridge, 41°17'54"N, 72°54'21"W, at the head of the main harbour where the deep-draft wharves are (volume 2, chapter 8);
- Portsmouth (New Hampshire): the Avery Lane wharf in Newington, 43.1088 N, 70.7999 W (dock record), for the "receipt of asphalt, liquefied petroleum gas, and
  methyl-methacrylate"; searoute's point of that harbour has the code of Portsmouth in Virginia, so it is not used;
- Providence: berths 5 and 6 of the city's terminal, 41.7906 N, 71.3817 W (dock record), "Receipt of miscellaneous dry-bulk commodities, liquefied petroleum gas, caustic soda,
  and latex";
- Perth Amboy: wharf 2 of the Buckeye terminal, 40.5344 N, 74.2534 W (dock record), the deepest of the oil wharves of the town;
- Port Canaveral: tanker berth 1, 28.4087 N, 80.6081 W (dock record), "Receipt of petroleum products, asphalt, and cement"; searoute's point is 5 km to the south;
- Port Hueneme: wharf 1 of the Oxnard Harbor District, 34.1475 N, 119.2058 W (dock record); searoute's point is 12 km to the south-east;
- Crockett: "built around The California and Hawaiian Sugar Company Refinery", whose wharf serves for the "receipt and shipment of sugar products" (volume 7, chapter 7);
  the chapter gives no position, the dock record does: berths 1 to 5, 38.0572 N, 122.2203 W, "Receipt of unrefined sugar and plant supplies";
- San Pablo Bay: the wharf at Oleum, on Davis Point, 38°03'18"N, 122°15'37"W (volume 7, chapters 2 and 7); the other deep-draft wharf of that shore, a mile to the east,
  is at Selby, a customs port of its own (2827);
- Portland (Oregon): Terminal 4 of the Port of Portland, berths 410 and 411, 45.6011 N, 122.7753 W (dock record), "Receipt and shipment of miscellaneous dry-bulk commodities";
- Panama City: the Port Authority's West Berths 1 to 3 on Dyers Point, 30.1775 N, 85.7328 W (dock record); searoute's point is 7.6 km to the west;
- Port Lavaca: the liquid cargo berths at Point Comfort, 28°38'37"N, 96°33'05"W, for the "receipt of ammonia" (volume 5, chapter 11: "Port Lavaca-Point Comfort is a customs
  port of entry"); searoute's point is the town, across the bay;
- San Juan: the oil dock in the south of the harbour, 18°25'42"N, 66°06'38"W (volume 5, chapter 13); searoute's point is on the coast, 10 km to the west.
Three customs ports that searoute's list lacks have the point that the atlas already gave them, with its origin: Gramercy and Wilmington (North Carolina) in MANUAL_EXTRA of
port_pages.py, and Lake Charles in MANUAL of ports.py, at Cameron, where the ship channel meets the Gulf, 50 km south of the city.
Ponce and Fajardo keep searoute's point: only their names say Puerto Rico, which "is a Customs district within the U.S. Customs territory", its trade "included in the U.S. export
and import statistics" (Census Bureau, Guide to International Trade Statistics): the ports of the island are ports of the United States here, as in the customs data of the lanes. So are
those of the Virgin Islands, whose trade with foreign countries the same guide counts "even though the Virgin Islands of the United States are not officially a part of the U.S.
Customs territory". The public pier of Fajardo has 8 to 12 feet of water, and the tankers of that coast call at Puerto Yabucoa, 38 km to the south-west (volume 5, chapter 13): no page read
says under which customs port they are entered, so the point stays that of the name.

Three customs ports have the place where the ships of a cargo call, which has another name:
- Marcus Hook and Eddystone for Chester, whose own wharves have 15 to 20 feet of water. Marcus Hook, three miles down the river, "is an important petroleum center where large
  quantities of crude oil are received" (Coast Pilot 3, chapter 6). The other cargoes, steel first, have Eddystone, the next town up the river: the terminal of Penn Marine there has 35 feet
  of water, for the "Receipt and shipment of conventional-and-containerized general cargo, contract cargo, and forest products in foreign-and-domestic trade" (39.8501 N, 75.3415 W, which is
  searoute's point), and no other wharf of Chester or Eddystone has a dock record that names general cargo or "Primary Iron and Steel Products". Lower down, the record
  of the pier of Oceanport, for dry bulk, just below Marcus Hook in Delaware, names steel products beside other cargoes. Higher up, on the other bank at Paulsboro, in New Jersey (mile 77,
  where Eddystone is at mile 73), so do those of two oil terminals, and the Paulsboro Marine Terminal has 40 feet of water for the "Receipt of steel slabs";
- the Louisiana Offshore Oil Port for Morgan City, for crude oil alone. Its tankers are cleared "by personnel assigned to the Morgan City port of entry" (Federal Register, 9 May 1994,
  LOOP below); its platforms are "centered at" 28°53'07"N, 90°01'30"W (33 CFR 150.940, in Coast Pilot 5, chapter 2), and the wharf of the Port of Morgan City has 12 feet of water
  (chapter 9). searoute's point of the terminal is 39 km to the south: the minutes were read as decimals;
- Limetree Bay, on the south coast of Saint Croix, for Christiansted, on the north coast, whose harbour channel had 14 feet of water in 2022. "Large tankers call here to deliver
  crude oil and to load petroleum and petrochemical products" (Coast Pilot 5, chapter 14; the dock record gives 17.7003 N, 64.7500 W), and the one cargo that needs it is refined
  products.
Wilmington (Delaware) keeps searoute's point, in the port of that city. The crude oil that the customs port receives lands 17 km down the river, at the piers of the refinery of Delaware
City (dock record: "Receipt of crude oil; and bunkering tankers berthed at wharf").
"""

PAGE = "https://www.census.gov/foreign-trade/data/PORTHS6MM.html"
DOCKS = "https://services7.arcgis.com/n1YM8pTrFmm7L4hs/ArcGIS/rest/services/Docks/FeatureServer/0"  # US Army Corps of Engineers, Navigation Facilities (Dock)
LOOP = "https://www.govinfo.gov/content/pkg/FR-1994-05-09/html/94-11005.htm"  # the customs service of the Louisiana Offshore Oil Port

# private codes for New Haven, Portsmouth, Perth Amboy, Crockett, San Pablo Bay and Portland (Oregon): their UN/LOCODE was not read
MANUAL_EXTRA = {
    "USHVN": ("New Haven", "USA", -72.906, 41.298),
    "USPSM": ("Portsmouth (New Hampshire)", "USA", -70.8, 43.109),
    "USPVD": ("Providence", "USA", -71.382, 41.791),
    "USPAY": ("Perth Amboy", "USA", -74.253, 40.534),
    "USPCV": ("Port Canaveral", "USA", -80.608, 28.409),
    "USLPT": ("Louisiana Offshore Oil Port", "USA", -90.025, 28.885),
    "USNTD": ("Port Hueneme", "USA", -119.206, 34.148),
    "USCKT": ("Crockett (California)", "USA", -122.22, 38.057),
    "USSPB": ("San Pablo Bay (California)", "USA", -122.26, 38.055),
    "USPDX": ("Portland (Oregon)", "USA", -122.775, 45.601),
    "USPLV": ("Port Lavaca-Point Comfort", "USA", -96.551, 28.644),
    "USPCP": ("Panama City (Florida)", "USA", -85.733, 30.178),
    "PRSJU": ("San Juan (Puerto Rico)", "USA", -66.111, 18.428),
    "PRPSE": ("Ponce (Puerto Rico)", "USA", -66.618, 17.975),
    "PRFAJ": ("Fajardo (Puerto Rico)", "USA", -65.633, 18.333),
    "VILIB": ("Limetree Bay (Virgin Islands)", "USA", -64.75, 17.7),
}

RENAME = {
    "USPWM": "Portland (Maine)",
    "USILG": "Wilmington (Delaware)",
    "USDET": "Detroit",
    "USMRZ": "Martinez (California)",
    "USRIC": "Richmond (California)",
    "USSEA": "Seattle",
    "USOGG": "Kahului (Hawaii)",
}

ARRIVAL_PORTS = {
    "0101": ("USPWM", "us-atlantic"),
    "0131": ("USPSM", "us-atlantic"),
    "0401": ("USBOS", "us-atlantic"),
    "0412": ("USHVN", "us-atlantic"),
    "0502": ("USPVD", "us-atlantic"),
    "1001": ("USNYC", "us-atlantic"),
    "1003": ("USEWR", "us-atlantic"),
    "1004": ("USPAY", "us-atlantic"),
    "1101": ("USPHL", "us-atlantic"),
    "1102": ("USESX", "us-atlantic"),
    ("1102", "crude-oil"): ("USMAH", "us-atlantic"),
    "1103": ("USILG", "us-atlantic"),
    "1303": ("USBAL", "us-atlantic"),
    "1401": ("USHNV", "us-atlantic"),
    "1501": ("USILM", "us-atlantic"),
    "1511": ("USMRH", "us-atlantic"),
    "1601": ("USCHS", "us-atlantic"),
    "1701": ("USSSI", "us-atlantic"),
    "1703": ("USSAV", "us-atlantic"),
    "1801": ("USTPA", "us-gulf"),
    "1803": ("USJAX", "us-atlantic"),
    "1816": ("USPCV", "us-atlantic"),
    "1818": ("USPCP", "us-gulf"),
    "1821": ("USPME", "us-gulf"),
    "1901": ("USMOB", "us-gulf"),
    "1903": ("USPGL", "us-gulf"),
    ("2001", "crude-oil"): ("USLPT", "us-gulf"),
    "2002": ("USMSY", "us-gulf"),
    "2010": ("USGRY", "us-gulf"),
    "2017": ("USLCH", "us-gulf"),
    "2101": ("USPOA", "us-gulf"),
    "2301": ("USBRO", "us-gulf"),
    "2501": ("USSAN", "us-west"),
    "2704": ("USLAX", "us-west"),
    "2709": ("USLGB", "us-west"),
    "2713": ("USNTD", "us-west"),
    "2810": ("USSCK", "us-west"),
    "2811": ("USOAK", "us-west"),
    "2812": ("USRIC", "us-west"),
    "2815": ("USCKT", "us-west"),
    "2820": ("USMRZ", "us-west"),
    "2829": ("USSPB", "us-west"),
    "2904": ("USPDX", "us-pnw"),
    "2905": ("USLOG", "us-pnw"),
    "2909": ("USKAM", "us-pnw"),
    "3001": ("USSEA", "us-pnw"),
    "3002": ("USTIW", "us-pnw"),
    "3010": ("USOTS", "us-pnw"),
    "3126": ("USANC", None),
    "3201": ("USHNL", None),
    "3203": ("USOGG", None),
    "3801": ("USDET", "us-lakes"),
    "3901": ("USCHI", "us-lakes"),
    "4101": ("USCLE", "us-lakes"),
    "4904": ("PRFAJ", "caribbean"),
    "4908": ("PRPSE", "caribbean"),
    "4909": ("PRSJU", "caribbean"),
    ("5104", "refined-products"): ("VILIB", "caribbean"),
    "5201": ("USMIA", "us-atlantic"),
    "5203": ("USPEF", "us-atlantic"),
    "5301": ("USHOU", "us-gulf"),
    "5310": ("USGLS", "us-gulf"),
    "5311": ("USFPO", "us-gulf"),
    "5312": ("USCRP", "us-gulf"),
    "5313": ("USPLV", "us-gulf"),
}
