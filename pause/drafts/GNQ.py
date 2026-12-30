import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
G = K['Country']('GNQ', 'equatorial-guinea')
MO = 'Maritime Optima, 30 December 2026'
G.add('ceiba-okume', 'Ceiba and Okume (Block G)', 'field', ['crude-oil'], (9.2283, 1.4092), page=3, s='operator-reports',
      operator='Trident Energy (operator 40.375%, Panoro Energy 54.625%, GEPetrol 5%)', owner=G.own(2, s='operator-reports', y=2026, since='2026-06'), opened=2000,
      output=out(20.4, 'kb/d', 2025, 'production', 'crude oil, average of the year, all partners together', '20,376 barrels a day'),
      status='operating', statusAsOf='2026-11',
      note="The offshore field of Ceiba and the five fields of the Okume Complex, worked together. Ceiba lies about 35 km off the mainland coast (Oil & Gas Journal, 25 February 2026), and its production ship also exports the oil of the Okume Complex (Offshore Magazine, 2 March 2026). "
           f"The shares of Trident and GEPetrol are those printed before Panoro bought Kosmos Energy's share, in June 2026. The point is the production ship of Ceiba ({MO}).",
      _use=[1, 2, 3, 6, 7, (8, 'the production of the block in August 2026'), (9, 'how the oil of the Okume Complex is exported'), (10, 'where the Ceiba field lies'), 11])
G.add('zafiro', 'Zafiro (Block B)', 'field', ['crude-oil'], (8.0833, 3.8), page=17, s='trade-press', operator='GEPetrol (Equatorial Guinean state company)', owner=G.own(13, y=2024, since='2024'), opened=1996,
      status='not-stated',
      note="Offshore field west of Bioko, near the border with Nigeria. Its output fell after the floating unit Zafiro Producer was shut down in 2022 and scrapped (Offshore Magazine, 21 October 2023); GEPetrol took over from ExxonMobil in 2024. "
           f"The pages of 2026 read here do not say whether it produces. The point is the storage ship Serpentina ({MO}).",
      _use=[13, 17, (19, 'the Zafiro Producer platform, and the output since'), 24, (25, 'the ships at the terminal at the end of December 2026'), (26, 'how the oil of the field is stored and loaded')])
G.add('alba', 'Alba', 'field', ['natural-gas', 'crude-oil', 'lpg'], (8.5164, 3.9787), page=28, s='operator-reports', operator='ConocoPhillips (operator, 64.2% of the Alba Unit)', owner=dict(y=2025), opened=1991,
      output=out(1.54, 'bcm/y', 2025, 'production', "natural gas, share only: ConocoPhillips' part of the field", '149 million cubic feet a day'),
      status='operating', statusAsOf='2026-10',
      note="Offshore gas and condensate field, 32 km from Malabo. Its gas goes to the plant of Punta Europa, which takes the condensate and the liquefied petroleum gas out of it (ConocoPhillips, annual report for 2025); with the gas of Alen it then feeds the LNG plant "
           f"(Wood Mackenzie, 5 October 2026). The point is from {MO}.",
      _use=[27, 28, 31, 32, (34, 'where the gas and the condensate of the field go'), (35, 'where the field lies'), 36])
G.add('aseng-alen', 'Aseng and Alen (Blocks I and O)', 'field', ['crude-oil', 'natural-gas'], (9.138, 3.3757), page=42, s='trade-press', operator='Noble Energy, a subsidiary of Chevron (38% of Block I, 45% of Block O)', owner=G.own(38, s='operator-reports', y=2025), opened=2011,
      capacity=fig(80, 'kb/d', None, 'crude oil, production capacity of the ship of Aseng', '80,000 barrels a day'),
      status='operating', statusAsOf='2026-10',
      note="Two offshore fields between Bioko and the mainland. Aseng gives oil, since November 2011; Alen gives condensate, since July 2013, which goes to the production ship of Aseng (Offshore Technology, 9 June 2016), and gas, since 2021 (Wood Mackenzie, 5 October 2026). "
           "Glencore, a partner in both blocks, counts 15.7 million barrels of oil equivalent for its fields in the country in 2025, gas included, the shares of all the partners together (29 January 2026). The first gas of Aseng is expected in 2028, for the LNG plant (Baird Maritime, 15 October 2026). "
           f"The point is the production ship of Aseng ({MO}).",
      _use=[38, 39, 41, 42, 45, 46, (47, 'when the first of the two fields began, and what it gives'), (48, 'the start of Alen'), (51, 'the gas of Aseng: when it is to start'), 52, (53, 'where the two fields lie, and where the condensate of Alen goes')])
G.add('punta-europa', 'Punta Europa', 'port', ['crude-oil', 'lng', 'lpg'], (8.7235, 3.7874), page=61, s='operator-reports',
      status='operating', statusAsOf='2026-12', coord='approx',
      note="Terminal on Bioko beside the LNG, methanol and liquefied petroleum gas plants of the country (Energy Capital & Power, 7 April 2026). The liquefied petroleum gas plant belongs to Alba Plant LLC (ConocoPhillips 52.2%, Chevron 27.8%, SONAGAS 20%) and takes condensate and liquefied petroleum gas out of the gas of the Alba field (ConocoPhillips, annual report for 2025), "
           "up to 65,000 and 20,000 barrels a day (Columbia Center on Sustainable Investment, May 2014). The methanol plant stands still (ConocoPhillips, annual report for 2025). "
           f"Position from {MO}.",
      _use=[54, 55, 56, 57, 59, 60, (61, 'what the plant takes out of the gas, and what becomes of it'), (62, 'the state of the methanol plant'), (63, 'the plants that stand at Punta Europa'), 64])
SITES = G.sites
