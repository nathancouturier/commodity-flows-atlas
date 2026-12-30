"""
Ports up a river or a fjord that the sea network does not follow: the leg of their routes to the sea.

The sea network (searoute) ends on the coast. A port far up an estuary has no node near it, and the router used to snap
it to the nearest node, which can be on another stretch of coast (Rouen, 53 km from the network, went to a node near
Dieppe: barley from France to the Netherlands read 196 nm, less than Le Havre to Rotterdam, 246 nm). A port in RIVER_LEGS
is routed from `mouth`, a node of the network, and the leg is added to the distance of every route and every alternative
that starts or ends at the port (routing.route()). The drawn line runs from the port's own point to the mouth in one straight
segment, and the lane and route pages say so. The pages' notes are written here from the table, so that a note never says more
than the table does.

Each row: the port code, the river, the mouth (name and the coordinates of a node of the network: a test checks that it is one),
the length of the leg in km as the page gives it, and the page with the sentence that gives it. The leg in nautical miles is
the length divided by the nautical mile (pipeline/common/constants.py), rounded.

Where no page read gives the length by river between the port and the mouth, the row says "measure": "straight": its km is the
straight line between the port's own point and the mouth (ports._km), which is the segment the map draws and is shorter than the
river. The figure is typed once and a test recomputes it from the two points; the note calls it an Atlas measure. "by" says what
the ship sails when it is not a river ("water", for a fjord). A test also
requires every leg to be at least as long as the straight line between its two ends (a figure shorter than that cannot be the
length by river between them: review GV9A.1).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import constants as CN  # noqa: E402  (the nautical mile, with the page that gives it)

RIVER_LEGS = {
    # Port de Rouen (French Wikipedia, CC BY-SA 4.0, read 24 November 2026), section on the port's activity: "L'activité portuaire se
    # répartit tout au long de la Seine entre Rouen et Honfleur sur environ 120 km." (the port's activity is spread along the Seine
    # between Rouen and Honfleur over about 120 km). The mouth is the node of the network nearest to Honfleur (3.5 km), in the estuary:
    # the network's own path from it to the open sea passes Le Havre (8 to 10 nm), so a route from Rouen is the 65 nm of the river
    # plus the estuary plus the sea route of Le Havre, which is what a ship sails.
    "FRURO": {
        "river": "Seine",
        "mouth_name": "Honfleur",
        "mouth": [0.267638, 49.434681],
        "km": 120,
        "s": "wikipedia",
        "url": "https://fr.wikipedia.org/wiki/Port_de_Rouen",
        "page": "Port de Rouen, French Wikipedia",
        "sentence": "L'activité portuaire se répartit tout au long de la Seine entre Rouen et Honfleur sur environ 120 km. "
                    "The same page gives another figure: \"Bien que le port de Rouen soit situé à 80 km de l'estuaire par le fleuve et à 6 heures de navigation\". "
                    "The 80 km are to the estuary; the 120 km are to Honfleur, at the far end of the estuary, where the node of the network is.",
    },
    # Weser (English Wikipedia, CC BY-SA 4.0, read 24 November 2026), introduction: "The Weser begins at Hannoversch Münden through the
    # confluence of the Werra and Fulda. It passes through the Hanseatic city of Bremen. Its mouth is 50 km (31 mi) further north opposite
    # the ports of Bremerhaven and Nordenham." The page places Bremen on the Weser above Bremerhaven but gives no length by river between
    # the two: its 50 km is a distance to the north, shorter than the straight line from the port's point to the node of Bremerhaven that
    # the router already used for Bremen (56.5 km), so it cannot be the length of the leg (review GV9A.1; a second page, the German
    # Wikipedia article on the river, was read on the same day and gives no figure for this stretch in the part that could be read).
    # The leg is therefore the straight line, the segment the map draws: an Atlas measure, shorter than the river.
    "DEBRE": {
        "river": "Weser",
        "mouth_name": "Bremerhaven",
        "mouth": [8.536713, 53.55888],
        "km": 56.47,  # ports._km between the port's point and the mouth: 56.474 (a test recomputes it)
        "measure": "straight",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Weser",
        "page": "Weser, English Wikipedia",
        "sentence": "The Weser begins at Hannoversch Münden through the confluence of the Werra and Fulda. It passes through the Hanseatic city of Bremen. "
                    "Its mouth is 50 km (31 mi) further north opposite the ports of Bremerhaven and Nordenham. "
                    "(The page gives a distance to the north, not a length by river between Bremen and Bremerhaven: the leg is the straight line "
                    "between the port and the mouth, 56.5 km.)",
    },
    # Sunndalsfjorden (English Wikipedia, CC BY-SA 4.0, read 29 December 2026): the alumina quay of Hydro stands at the head of the fjord. The page gives the length of
    # the inner fjord only (17 km), not the way from Sunndalsora to the sea near Kristiansund, where the node of the network is: the leg is the straight line.
    "NOSUN": {
        "river": "Sunndalsfjord",
        "mouth_name": "Kristiansund",
        "mouth": [7.814026, 63.144741],
        "km": 64.96,  # ports._km between the port's point and the mouth (a test recomputes it)
        "measure": "straight",
        "by": "water",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Sunndalsfjorden",
        "page": "Sunndalsfjorden, English Wikipedia",
        "sentence": "The 17 km long Sunndalsfjorden comprises the southern end of the main Tingvollfjorden. "
                    "(The page gives the length of the inner fjord, not the way from Sunndalsora to the sea at Kristiansund: the leg is the straight line "
                    "between the port and the mouth, 65.0 km.)",
    },
    # Narvik, at the head of the Ofotfjord, which opens on the Vestfjord (English Wikipedia, CC BY-SA 4.0, read 30 December 2026). The nearest node of the network, 54 km away,
    # is on the straits north of Harstad ("near" says so): from it the router went round the Lofoten islands by the north, 1,294 nm to Rotterdam. Ore ships go down the two
    # fjords. The mouth is the node of the network at the end of the Vestfjord. The page gives the length of the Ofotfjord only: the leg is the straight line.
    "NONVK": {
        "river": "Ofotfjord and the Vestfjord",
        "mouth_name": "the sea off Bodo",
        "mouth": [13.524866, 67.275137],
        "km": 203.87,  # ports._km between the port's point and the mouth (a test recomputes it)
        "measure": "straight",
        "by": "water",
        "near": "the nearest node of the network is on another water",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Ofotfjord",
        "page": "Ofotfjord, English Wikipedia",
        "sentence": "Lødingen Municipality (and beyond that all of Lofoten) and the large Vestfjord are located west-south-west of the Ofotfjord. "
                    "(The page gives the length of the Ofotfjord, not the way from Narvik by the Ofotfjord and the Vestfjord to the sea off Bodo: the leg is the straight line "
                    "between the port and the mouth.)",
    },
    # The next four rows (Wikipedia, CC BY-SA 4.0, pages read on 29 December 2026): the page places the port on its river and gives no length by river to the node of the
    # network at the mouth, so the leg is the straight line, as for Bremen. Bauxite leaves Brazil from Porto Trombetas and reaches Canada at Port-Alfred; iron ore and
    # direct-reduced iron leave Venezuela from the Orinoco.
    "BRTMT": {
        "river": "Trombetas and the Amazon",
        "mouth_name": "Macapa",
        "mouth": [-50.822754, 0.131836],
        "km": 643.28,
        "measure": "straight",
        "s": "wikipedia",
        "url": "https://pt.wikipedia.org/wiki/Rio_Trombetas",
        "page": "Rio Trombetas, Portuguese Wikipedia",
        "sentence": "O rio Trombetas é um curso de água que banha o estado do Pará, no Brasil. (The page names the mining port on its bank and gives no length by river "
                    "down the Trombetas and the Amazon to the node of the network near Macapa: the leg is the straight line between the two.)",
    },
    "CAPAF": {
        "river": "Saguenay",
        "mouth_name": "the Saint Lawrence",
        "mouth": [-69.625854, 47.820539],
        "km": 108.93,
        "measure": "straight",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Saguenay_River",
        "page": "Saguenay River, English Wikipedia",
        "sentence": "The city of Saguenay is on the river, which drains into the Saint Lawrence River. (The page gives no length from Port-Alfred, on a bay of the "
                    "Saguenay, to the node of the network on the Saint Lawrence: the leg is the straight line between the two.)",
    },
    "VEPZO": {
        "river": "Orinoco",
        "mouth_name": "the Boca Grande",
        "mouth": [-60.545654, 8.581021],
        "km": 238.33,
        "measure": "straight",
        "s": "wikipedia",
        "url": "https://es.wikipedia.org/wiki/Puerto_Ordaz",
        "page": "Puerto Ordaz, Spanish Wikipedia",
        "sentence": "La mayor parte del tráfico fluvial sobre el río Orinoco tiene como destino este puerto. (The page gives no length by river from the port to the "
                    "Boca Grande of the delta, where the node of the network is: the leg is the straight line between the two.)",
    },
    "VEPLA": {
        "river": "Orinoco",
        "mouth_name": "the Boca Grande",
        "mouth": [-60.545654, 8.581021],
        "km": 238.17,
        "measure": "straight",
        "s": "wikipedia",
        "url": "https://es.wikipedia.org/wiki/Ciudad_Guayana",
        "page": "Ciudad Guayana, Spanish Wikipedia",
        "sentence": "Ciudad Guayana está conformada por las localidades de San Félix y Puerto Ordaz, la ciudad ubicada en la desembocadura del Río Caroní. (Palua is the "
                    "quay of San Félix on the Orinoco. The page gives no length by river to the Boca Grande of the delta: the leg is the straight line between the two.)",
    },
    # Port Kavkaz, on the Kerch Strait: the nearest node of the network is in the Sea of Azov, to the north ("near" says so), and the ships for the Black Sea go down the strait
    # (English Wikipedia, CC BY-SA 4.0, read 30 December 2026). The mouth is the node of the network south of the strait.
    "RUKZP": {
        "river": "Kerch Strait",
        "mouth_name": "the Black Sea",
        "mouth": [36.4, 45],
        "km": 43.74,  # ports._km between the port's point and the mouth (a test recomputes it)
        "measure": "straight",
        "by": "water",
        "near": "the nearest node of the network is on another water",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Port_Kavkaz",
        "page": "Port Kavkaz, English Wikipedia",
        "sentence": "Port Kavkaz is a small harbour on the Chushka Spit in Krasnodar Krai, Russia, on the eastern side of Kerch Strait. (The page gives no length from the port to the "
                    "Black Sea: the leg is the straight line between the port and the node of the network south of the strait.)",
    },
    # Izmail, on the Chilia arm of the Danube: 46 km from the coast of the map, but the nearest node of the network is the port of Constanta ("near" says so), so that a voyage to Izmail
    # ended at Constanta. The mouth is the node of the network in the open sea off the delta. Fact sheet of the port, Danube Commission, 7 July 2022, read 30 December 2026.
    "UAIZM": {
        "river": "Danube",
        "mouth_name": "the Black Sea",
        "mouth": [30.114413, 44.090652],
        "km": 171.02,  # ports._km between the port's point and the mouth (a test recomputes it)
        "measure": "straight",
        "near": "the nearest node of the network is the port of Constanta, on another water",
        "s": "public-agencies",
        "url": "https://www.danubecommission.org/uploads/doc/Solidarity_UA_EU/Factsheets/Port_factsheet_Izmail_07.07.2022.pdf",
        "page": "Fact sheet of the port of Izmail, Danube Commission",
        "sentence": "The water area of the port includes the water area of the Kiliya mouth of the Danube river from 81 to 97 kilometers. (The page places the port on the river and gives no "
                    "length from it to the node of the network in the Black Sea: the leg is the straight line between the two.)",
    },
    # Convent and Gramercy, on the Mississippi above New Orleans: nearer than 50 km to the network, but its nearest nodes are in Lake Maurepas and in the canal of
    # Houma, not on the river ("near" says so). Their routes start at the node of New Orleans.
    "USCEN": {
        "river": "Mississippi",
        "mouth_name": "New Orleans",
        "mouth": [-90.029526, 29.955827],
        "km": 78.74,
        "measure": "straight",
        "near": "the nearest node of the network is on another water",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Convent,_Louisiana",
        "page": "Convent, Louisiana, English Wikipedia",
        "sentence": "Located on the east bank of the Mississippi River, the town is only 16 ft above sea level. (The page gives no length by river to New Orleans: "
                    "the leg is the straight line between the two.)",
    },
    "USGRY": {
        "river": "Mississippi",
        "mouth_name": "New Orleans",
        "mouth": [-90.029526, 29.955827],
        "km": 62.56,
        "measure": "straight",
        "near": "the nearest node of the network is on another water",
        "s": "wikipedia",
        "url": "https://en.wikipedia.org/wiki/Gramercy,_Louisiana",
        "page": "Gramercy, Louisiana, English Wikipedia",
        "sentence": "The town of Gramercy is bordered on the west by the town of Lutcher and on the south by the Mississippi River. (The page gives no length by river "
                    "to New Orleans: the leg is the straight line between the two.)",
    },
    # Stockton, on the San Joaquin: 36 km from the coast of the map, but the nearest node of the network is 66 km down the river, in Suisun Bay ("near" says so).
    # Coast Pilot 7 (National Oceanic and Atmospheric Administration, edition of 27 December 2026, chapter 7, read 30 December 2026).
    "USSCK": {
        "river": "San Joaquin",
        "mouth_name": "Suisun Bay",
        "mouth": [-122.057419, 38.065392],
        "km": 66.13,
        "measure": "straight",
        "near": "the nearest node of the network is 66 km down the river",
        "s": "public-agencies",
        "url": "https://nauticalcharts.noaa.gov/publications/coast-pilot/files/cp7/CPB7_C07_WEB.pdf",
        "page": "Coast Pilot 7, chapter 7",
        "sentence": "San Joaquin River rises in the Sierra Nevada, flows 275 miles in a west direction, and enters Suisun Bay through New York Slough. The winding river is "
                    "navigable for deep-draft vessels to Stockton. (The page gives no length by river from Stockton to the node of the network in Suisun Bay: the leg is the "
                    "straight line between the two.)",
    },
}


def nm_of(leg):
    """Length of a river leg in nautical miles, whole."""
    return round(leg["km"] / CN.KM_PER_NAUTICAL_MILE)


def note(leg, port_name):
    """The one sentence of the lane, route and finder pages: the leg (the figures come from the table), that the distance includes it, and
    that the line is drawn straight to the mouth. The page that gives the length is named once; the page's link follows it (GV7B.7)."""
    if leg.get("measure") == "straight":  # no page read gives the length by river: the straight line, said to be the atlas's own measure
        return (f"{port_name} is up the {leg['river']} from {leg['mouth_name']}: the distance includes {nm_of(leg)} nm, the straight line drawn "
                f"between the two ({round(leg['km'])} km, an Atlas measure: no page read gives the length by {leg.get('by', 'river')}).")
    return (f"{port_name} is {nm_of(leg)} nm up the {leg['river']} from {leg['mouth_name']} ({leg['km']} km, {leg['page'].split(', ')[0]} page): "
            f"included in the distance; the line runs straight from the port to {leg['mouth_name']}.")


def public(code, port_name):
    """What the lane and pairs files publish for a port with a leg: {river, mouth, km, nm, s, url, n}, or None."""
    leg = RIVER_LEGS.get(code)
    if not leg:
        return None
    return {"river": leg["river"], "mouth": leg["mouth_name"], "km": leg["km"], "nm": nm_of(leg), "s": leg["s"], "url": leg["url"],
            "n": note(leg, port_name)}


_points = {}


def by_point():
    """{(lon, lat) of the port rounded to 4 decimals: leg + its code}: the router works on points, not on codes."""
    if not _points:
        import ports as P  # noqa: E402  (ports does not import the router)
        for code, leg in RIVER_LEGS.items():
            x, y = P.port(code)["at"]
            _points[(round(x, 4), round(y, 4))] = {**leg, "code": code, "nm": nm_of(leg)}
    return _points


def leg_at(pt):
    """The leg of the port at [lon, lat], or None."""
    return by_point().get((round(pt[0], 4), round(pt[1], 4)))
