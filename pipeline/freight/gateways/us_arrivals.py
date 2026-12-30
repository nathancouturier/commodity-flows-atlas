"""The port of arrival behind each customs port of the United States' imports.

The Census Bureau publishes the imports of 2024 by customs port of unlading and country of origin (data/freight/port-split/usa-discharge.json, written by
build_port_arrivals.py). A lane into the United States ends in the customs district that received the most of that cargo from that seller, and in the two largest
when none has half; in the district, at the customs port that received the most (ports.measured_arrivals(); METHODOLOGY section 3, "The port of arrival of a
United States import"). No page is needed to choose the port: the file names it. This table only says which point of the atlas stands for each customs port.

ARRIVAL_PORTS = {customs port of Schedule D: (port code, freight zone or None)}

A customs port is an area with several harbours, not a berth: the point is the port of that name, except where a line below says otherwise. A customs port that a lane needs
and that this table lacks stops build_port_arrivals.py, which prints it: add it here.

The points of MANUAL_EXTRA come from the Coast Pilot of the National Oceanic and Atmospheric Administration, editions of 27 December 2026, and, for Crockett and Panama City,
from the dock records of the US Army Corps of Engineers (DOCKS below), all read on 30 December 2026:
- New Haven: the Tomlinson Bridge, 41°17'54"N, 72°54'21"W, at the head of the main harbour where the deep-draft wharves are (volume 2, chapter 8);
- Crockett: "built around The California and Hawaiian Sugar Company Refinery", whose wharf serves for the "receipt and shipment of sugar products" (volume 7, chapter 7);
  the chapter gives no position, the dock record does: berths 1 to 5, 38.0572 N, 122.2203 W, "Receipt of unrefined sugar and plant supplies";
- San Pablo Bay: the wharf at Oleum, on Davis Point, 38°03'18"N, 122°15'37"W (volume 7, chapters 2 and 7); the other deep-draft wharf of that shore, a mile to the east,
  is at Selby, a customs port of its own (2827);
- Panama City: the Port Authority's West Berths 1 to 3 on Dyers Point, 30.1775 N, 85.7328 W (dock record); searoute's point is 7.6 km to the west;
- Port Lavaca: the liquid cargo berths at Point Comfort, 28°38'37"N, 96°33'05"W, for the "receipt of ammonia" (volume 5, chapter 11: "Port Lavaca-Point Comfort is a customs
  port of entry"); searoute's point is the town, across the bay;
- San Juan: the oil dock in the south of the harbour, 18°25'42"N, 66°06'38"W (volume 5, chapter 13); searoute's point is on the coast, 10 km to the west.
Ponce keeps searoute's point: only its name says Puerto Rico, which "is a Customs district within the U.S. Customs territory", its trade "included in the U.S. export and import
statistics" (Census Bureau, Guide to International Trade Statistics): the two ports are ports of the United States here, as in the customs data of the lanes.

Marcus Hook stands for the customs port of Chester. Chester's own wharves have 15 to 20 feet of water; Marcus Hook, three miles down the river, "is an important petroleum center
where large quantities of crude oil are received" (Coast Pilot 3, chapter 6), and the only cargo that needs the customs port is crude oil.
"""

PAGE = "https://www.census.gov/foreign-trade/data/PORTHS6MM.html"
DOCKS = "https://services7.arcgis.com/n1YM8pTrFmm7L4hs/ArcGIS/rest/services/Docks/FeatureServer/0"  # US Army Corps of Engineers, Navigation Facilities (Dock)

# private codes for New Haven, Crockett and San Pablo Bay: their UN/LOCODE was not read
MANUAL_EXTRA = {
    "USHVN": ("New Haven", "USA", -72.906, 41.298),
    "USCKT": ("Crockett (California)", "USA", -122.22, 38.057),
    "USSPB": ("San Pablo Bay (California)", "USA", -122.26, 38.055),
    "USPLV": ("Port Lavaca-Point Comfort", "USA", -96.551, 28.644),
    "USPCP": ("Panama City (Florida)", "USA", -85.733, 30.178),
    "PRSJU": ("San Juan (Puerto Rico)", "USA", -66.111, 18.428),
    "PRPSE": ("Ponce (Puerto Rico)", "USA", -66.618, 17.975),
}

RENAME = {
    "USPWM": "Portland (Maine)",
}

ARRIVAL_PORTS = {
    "0101": ("USPWM", "us-atlantic"),
    "0401": ("USBOS", "us-atlantic"),
    "0412": ("USHVN", "us-atlantic"),
    "1003": ("USEWR", "us-atlantic"),
    "1101": ("USPHL", "us-atlantic"),
    "1102": ("USMAH", "us-atlantic"),
    "1303": ("USBAL", "us-atlantic"),
    "1401": ("USHNV", "us-atlantic"),
    "1501": ("USILM", "us-atlantic"),
    "1511": ("USMRH", "us-atlantic"),
    "1601": ("USCHS", "us-atlantic"),
    "1701": ("USSSI", "us-atlantic"),
    "1703": ("USSAV", "us-atlantic"),
    "1801": ("USTPA", "us-gulf"),
    "1818": ("USPCP", "us-gulf"),
    "1821": ("USPME", "us-gulf"),
    "1901": ("USMOB", "us-gulf"),
    "2002": ("USMSY", "us-gulf"),
    "2010": ("USGRY", "us-gulf"),
    "2101": ("USPOA", "us-gulf"),
    "2301": ("USBRO", "us-gulf"),
    "2501": ("USSAN", "us-west"),
    "2704": ("USLAX", "us-west"),
    "2709": ("USLGB", "us-west"),
    "2810": ("USSCK", "us-west"),
    "2811": ("USOAK", "us-west"),
    "2812": ("USRIC", "us-west"),
    "2815": ("USCKT", "us-west"),
    "2829": ("USSPB", "us-west"),
    "2909": ("USKAM", "us-pnw"),
    "3010": ("USOTS", "us-pnw"),
    "3126": ("USANC", None),
    "3901": ("USCHI", "us-lakes"),
    "4101": ("USCLE", "us-lakes"),
    "4908": ("PRPSE", "caribbean"),
    "4909": ("PRSJU", "caribbean"),
    "5203": ("USPEF", "us-atlantic"),
    "5301": ("USHOU", "us-gulf"),
    "5310": ("USGLS", "us-gulf"),
    "5311": ("USFPO", "us-gulf"),
    "5312": ("USCRP", "us-gulf"),
    "5313": ("USPLV", "us-gulf"),
}
