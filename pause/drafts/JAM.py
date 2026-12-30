import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
J = K['Country']('JAM', 'jamaica')
PAJ = 'Port Authority of Jamaica, January 2025'
J.add('jamalco', 'Jamalco (Halse Hall)', 'smelter', ['bauxite'], (-77.24099, 17.90126), page=3, s='operator-reports',
      operator='Jamalco (Century Aluminum 55%, Government of Jamaica 45%)', owner=J.own(1, y=2026), opened=1972,
      capacity=fig(1.4, 'Mt/y', 2025, 'alumina, about, the whole refinery', 'approximately 1.4 million tonnes'),
      output=out(1.0, 'Mt/y', 2025, 'production', 'alumina, about', 'approximately 1.0 million tonnes'),
      status='operating', statusAsOf='2026-11',
      note="Alumina refinery in Clarendon, fed by the company's own bauxite mines. A railway of its own, 18 km long, takes the alumina to the port of Rocky Point. "
           "In November 2026 the company was still working through a problem with the quality of its bauxite (Century Aluminum, 5 November 2026), and the Government was looking to sell its 45% "
           "(Jamaica Observer, 3 November 2026). " + OSM,
      _use=[1, 3, 5, 7, 8, 9, (10, 'how the alumina leaves the refinery, and where the port is'), (11, 'where the bauxite of the refinery comes from, and who buys the alumina')])
J.add('ewarton', 'Ewarton (Windalco)', 'smelter', ['bauxite'], (-77.08436, 18.17815), operator='Windalco (UC Rusal 100%)', owner=J.own(14, y=2026, since='2014'), opened=1959,
      capacity=cap(0.6, 'Mt/y', 'alumina', '600,000 metric tons', est=True),
      output=out(0.396, 'Mt/y', 2025, 'production', 'alumina made by Windalco, whose only refinery named by the page is this one (The Gleaner, 25 September 2026)', '396,000 tonnes'),
      status='operating', statusAsOf='2026-09',
      note="Alumina refinery in Saint Catherine. Windalco also runs its own bauxite mines, and the shipping terminal of Port Esquivel. Rusal was reported to be looking for a buyer for Windalco in September 2026 (The Gleaner, 25 September 2026). "
           "Opening year: Wood Mackenzie, December 2025. " + TOWN,
      coord='approx', _use=[14, 17, 19, 20, (22, 'a sale of the company'), (23, 'the bauxite that feeds the refinery, and how much was mined')])
J.add('alpart', 'Alpart (Nain)', 'smelter', ['bauxite'], (-77.60858, 17.96734), operator='Jiuquan Iron and Steel Company, JISCO (Chinese state)', owner=J.own(36, y=2026),
      capacity=cap(1.65, 'Mt/y', 'alumina', '1,650,000 metric tons', est=True),
      status='idle', statusAsOf='2026-11', statusNote='Out of production since 2019; the reopening was projected for the first quarter of 2027 (Jamaica Observer, 11 September and 23 November 2026)',
      note="Alumina refinery in Saint Elizabeth. JISCO plans to bring it back at about 2 Mt a year, in two steps (Jamaica Observer, 8 July 2026). "
           "Its port, Port Kaiser, was badly damaged by Hurricane Melissa in October 2025 (Jamaica Observer, 16 May 2026). " + OSM,
      _use=[36, 38, 39, (42, 'the damage to the port of the refinery, and what it changed')], _src=['https://www.jamaicaobserver.com/2026/11/23/new-ministry-marks-major-shift-jamaicas-mineral-resource-management-witter-says/'])
J.add('discovery-bay', 'Discovery Bay', 'mine', ['bauxite'], (-77.39681, 18.46191), operator='Discovery Bauxite Partners (Government of Jamaica 51%, Discovery Bauxite Operation Ltd. 49%)',
      capacity=cap(5.4, 'Mt/y', 'bauxite', '5,400,000 metric tons', est=True),
      output=out(2.02, 'Mt/y', 2024, 'exports', f'bauxite shipped through Port Rhoades, the port of Discovery Bay; wet or dry not stated ({PAJ})', '2,021,829 metric tons'),
      status='operating', statusAsOf='2026-09',
      note="Bauxite mine in Saint Ann, the only one of the country that exports its ore: to the alumina refinery of Gramercy, in Louisiana, and to other buyers (Wood Mackenzie, 15 January 2026). "
           "The country's output of crude bauxite fell by 37.6% between July and September 2026 against the same months of 2025 (Planning Institute of Jamaica, 24 November 2026). " + TOWN,
      coord='approx', _use=[27, 30, (32, 'which mines of the country export ore, and to whom'), (34, 'the output of crude bauxite and of alumina between July and September 2026')], _src=['https://marineinsight.com/know-more/10-major-ports-in-jamaica'])
J.port('port-rhoades', 'Port Rhoades (Discovery Bay)', ['bauxite'], 'port2330',
       "The bauxite port of Discovery Bay, in Saint Ann. Jamaica Bauxite Mining owns the port there (The Gleaner, 4 April 2025); the ore goes to the alumina refinery of Gramercy, in Louisiana (The Gleaner, 25 September 2026).",
       'JMPRH', '5b953d5e61b34e08980003fed173b21c', (-77.40682, 18.46146), page=47, s='port-authorities',
       output=out(2.02, 'Mt/y', 2024, 'exports', 'bauxite; wet or dry not stated', '2,021,829 metric tons'), status='operating', statusAsOf='2025-01', _use=[45, 46, 47, 30], _src=['https://marineinsight.com/know-more/10-major-ports-in-jamaica', 'https://ports.marinelink.com/ports/port/port-rhoades'])
J.port('rocky-point', 'Rocky Point', ['bauxite'], 'port2332',
       "The port of the Jamalco refinery, on the south coast: it ships alumina. Hurricane Beryl broke part of its conveyor in July 2024, and it was back at work in September of that year (The Gleaner, 20 September 2024).",
       'JMROP', 'b5b74411a0b542199b7210ba084c204f', (-77.14414, 17.81259), page=56, s='port-authorities',
       output=out(1.01, 'Mt/y', 2024, 'exports', 'alumina', '1,012,027 metric tons'), status='operating', statusAsOf='2026-03', _use=[55, 56, 58, 59, (61, 'the damage to the port, the repairs and the date of its return')])
J.port('port-esquivel', 'Port Esquivel', ['bauxite'], 'port949',
       "The port of Windalco, west of Kingston: it ships alumina (The Gleaner, 20 October 2020, and 25 September 2026).",
       'JMPEV', '0a64ddbd68b14632bdfe145656266fce', (-77.13154, 17.89282), page=65, s='port-authorities',
       output=out(0.605, 'Mt/y', 2024, 'exports', 'alumina', '605,358 metric tons'), status='operating', statusAsOf='2026-09', _use=[63, 64, 65])
J.add('petrojam-kingston', 'Kingston (Petrojam)', 'refinery', ['refined-products', 'crude-oil'], (-76.81708, 17.97910), page=72, s='trade-press', operator='Petrojam (Jamaican state)', owner=J.own(71, y=2026), opened=1964,
      capacity=fig(36, 'kb/d', None, 'the whole refinery; another page gives 35,000 (Our Today, 28 September 2024)', '36,000 barrels per day'),
      status='operating', statusAsOf='2026-09',
      note="The country's only oil refinery, in Kingston. Petrojam exported 4.5 million barrels of oil products in 2024 (Jamaica Observer, 25 May 2025). The refinery was closed for twenty-five days between July and September 2026 "
           "(Planning Institute of Jamaica, 24 November 2026), and a fire on 27 August kept some units shut (The Gleaner, 28 August 2026). The point is on Marcus Garvey Drive, the road on which the refinery stands (OpenStreetMap).", coord='approx',
      _use=[71, 72, 73, 75, 76, (74, 'the oil products sold abroad in 2024: how much, by whom'), (78, 'the closure of the refinery between July and September 2026'), (79, 'the fire of August 2026 and what stayed shut')])
J.port('kingston', 'Kingston', ['refined-products', 'crude-oil'], 'port572',
       "The country's main port, where cargo is also moved from one ship to another. The refinery of Petrojam stands in the city; the port authority counts 0.51 Mt of crude oil and 0.64 Mt of oil products landed for Petrojam in 2024, without naming the port.",
       'JMKIN', 'cc4f835488e44ce5bf2d1f574c45d109', (-76.80444, 17.9829), page=86, s='port-authorities',
       output=out(5.9, 'Mt/y', 2024, 'throughput', 'total domestic cargo of all kinds, without the cargo in transshipment (two tables of the bulletin differ a little: 5.90 and 5.93 Mt)', '5,930,340 metric tons'),
       status='operating', statusAsOf='2026-02', _use=[83, 84, 85, 86, 87, 88],
       _src=['https://past.jamaica-gleaner.com/article/business/20240531/petrojam-beef-power-facility'])
SITES = J.sites
