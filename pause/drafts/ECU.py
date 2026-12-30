import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
E = K['Country']('ECU', 'ecuador')
PEC = 'EP Petroecuador (Ecuadorian state)'
E.add('sacha', 'Sacha', 'field', ['crude-oil'], (-76.85, -0.3), page=2, s='trade-press', operator=PEC, owner=E.own(1, y=2026),
      output=out(77, 'kb/d', 2024, 'production', 'crude oil, average of the year', '76,980 barrels a day'),
      status='operating', statusAsOf='2026-10',
      note="Ecuador's most productive oil field, in Orellana Province, in the Amazon: 71,536 barrels a day on average from January to August 2026 (Primicias, 24 September 2026). "
           "Auca and Shushufindi come next in output (Primicias, 6 July 2026). "
           "The point is the canton of La Joya de los Sachas, where the field lies (position from Wikipedia), not the field itself.",
      coord='approx', _use=[1, 2, 3, 4, 5, (6, 'where the field lies'), (8, 'the fields that come next in output, with their figures and period')])
E.add('itt-block-43', 'ITT (Block 43)', 'field', ['crude-oil'], (-75.52917, -0.78361), page=11, s='trade-press', operator=PEC, owner=E.own(9, y=2026), opened=2016,
      output=out(41, 'kb/d', 2025, 'production', 'crude oil, average of January to November', '41,010 barrels a day'),
      status='operating', statusAsOf='2026-07',
      note="Ishpingo, Tambococha and Tiputini fields, in Orellana Province; the first two lie inside Yasuní National Park. In the vote of August 2023, 59% chose to stop the extraction "
           "and close the block step by step; 59 wells, about 24% of the total planned, had been closed for good by December 2025. From January to June 2026 the block still gave 42,105 barrels a day on average (Primicias, 28 July 2026). "
           "The point is the village of Tiputini (OpenStreetMap), not the fields.",
      coord='approx', _use=[9, 10, 11, 12, 13, (14, 'the vote of August 2023'), (15, 'the closing of the wells: how many, which share, which plan'), (16, 'where the three fields lie and whether they are inside the national park')])
E.add('sote', 'SOTE (Trans-Ecuadorian pipeline)', 'pipeline', ['crude-oil'], [(-76.88349, 0.08506), (-77.88992, -0.4634), (-79.49722, 0.31918), (-79.67675, 0.98284), (-79.7158, 1.0342)], page=19, s='trade-press', cs=['ECU'],
      operator=PEC, owner=E.own(17, y=2026), opened=1972, product='crude', length_km=497,
      capacity=fig(360, 'kb/d', None, "full capacity; another page gives up to 355,000 barrels a day (Teleamazonas, 21 July 2026)", '360,000 barrels a day'),
      output=out(261, 'kb/d', 2025, 'throughput', 'crude oil, average of the year', '260,550 barrels a day'),
      status='operating', statusAsOf='2026-10', statusNote='Pumping again after the fire of 1 October 2026 at the Baeza station (Primicias, 9 October 2026)',
      note="From Lago Agrio, in the Amazon, to the marine terminal of Balao, near Esmeraldas; it carried 70% of the crude oil moved by the two pipelines in the first half of 2026 (Primicias, 21 July 2026). "
           "The erosion of the Coca river stopped it for almost 23 days in July 2025; ten bypasses have been built since 2020 (Primicias, 19 June 2026).",
      coord='approx', _use=[17, 18, 19, 20, 21, 22, 23, (25, 'the route and the length of the pipeline'), (26, 'the stoppage of July 2025 and the bypasses built'), (27, 'the fire at a pumping station in October 2026'),
                            (37, 'the crude oil carried by the two pipelines in the first half of 2026 and the share of each')],
      _ask=[(E.url(19), 'SOTE: which capacity does the page give?', '360,000 barrels a day, full capacity')])
E.add('ocp', 'OCP (heavy crude pipeline)', 'pipeline', ['crude-oil'], [(-76.9, 0.05), (-77.89992, -0.4334), (-79.51722, 0.33918), (-79.68675, 0.97284), (-79.7453, 1.033)], page=30, s='trade-press', cs=['ECU'],
      operator='OCP Ecuador (Ecuadorian state 100%)', owner=dict(y=2025, since='2024-12'), opened=2003, product='crude', length_km=485,
      capacity=fig(450, 'kb/d', None, 'total capacity', '450,000 barrels a day'),
      output=out(188, 'kb/d', 2025, 'throughput', 'crude oil, average of January to July (Primicias, 28 August 2025)', '188,339 barrels a day'),
      status='operating', statusAsOf='2026-10',
      note="Second line from the oil fields of the northern Amazon to the marine terminal of Balao, near Esmeraldas. The State took it over on 1 December 2024, when the contract of the private operator "
           "was not renewed (Primicias, 1 December 2024). It carried part of Petroecuador's oil while the other pipeline, SOTE, was stopped in October 2026 (Primicias, 9 October 2026).",
      coord='approx', _use=[29, 30, 31, 32, 33, 34, (35, 'the route and the length of the pipeline'), (36, 'who took over the pipeline, and when')])
E.add('esmeraldas', 'Esmeraldas', 'refinery', ['refined-products', 'crude-oil'], (-79.69293, 0.93475), page=40, s='trade-press', operator=PEC, owner=E.own(38, y=2026),
      capacity=fig(110, 'kb/d', None, 'crude oil', '110,000 barrels a day'),
      output=out(68.4, 'kb/d', 2026, 'throughput', 'crude oil processed, average of January to September', '68,433 barrels a day'),
      status='suspended', statusAsOf='2026-12', statusNote='Stopped since 27 December 2026 after floods; the restart was planned for 30 or 31 December (Primicias and El Universo, 28 December 2026)',
      note="Ecuador's largest refinery. From January to September 2025, when an earthquake (25 April) and a fire (26 May) hit it, it ran at 41% of its capacity, against 62% in the same months of 2026 (Primicias, 28 October 2026). "
           f"The Balao terminal nearby exported 1.23 Mt of fuel oil no. 6 in 2025, and 1.79 Mt in 2024 (national port authority, yearbook of 2025). {OSM}",
      _use=[38, 39, 40, 41, (43, 'the floods of December 2026 and the planned restart'), (44, 'the fire of 2025 and the rate at which the refinery ran that year'), (46, 'the exports of fuel oil no. 6 by the Balao terminal in 2024 and 2025')],
      _src=['https://www.eluniverso.com/economia/industrias/situacion-reanudacion-operaciones-refineria-esmeraldas-fenomeno-de-el-nino-ministro-juan-carlos-blum-nota/'])
E.add('mirador', 'Mirador', 'mine', ['copper', 'gold', 'silver'], (-78.4356, -3.5781), page=49, s='operator-reports',
      operator='EcuaCorriente (CRCC-Tongguan Investment 100%)', owner=dict(y=2024, s='usgs-myb', url=K['myb']('ecuador'), read='2026-12'), opened=2019,
      capacity=fig(96, 'kt/y', 2026, 'copper in concentrate, design of phase 1 (20 Mt of ore a year); the USGS lists 110,000 t for 2024', '96,000 metric tons'),
      output=out(107, 'kt/y', 2024, 'production', 'copper in concentrate, estimate for all Ecuador, where the source lists no other copper mine (USGS Minerals Yearbook 2024)', '107,000 metric tons'),
      status='operating', statusAsOf='2026-10',
      note="Open-pit copper mine in Zamora Chinchipe Province. Phase 2, which would bring the two phases to about 200 kt/y of copper, has been ready since May 2025 and still waits for the State's permission "
           "(company notice of 5 January 2026; Primicias, 26 October 2026). CRCC-Tongguan Investment belongs to Tongling Nonferrous Metals (70%) and to a company of the China Railway Construction group (30%). "
           "The concentrate goes by truck to Puerto Bolívar. The point is from Wikipedia (Mirador mine).",
      _use=[47, 49, 50, 53, 54, 55, (56, 'the second phase of the mine: whether it is built and what it waits for'), (57, 'the way the concentrate leaves the mine and the port it goes to')])
E.add('fruta-del-norte', 'Fruta del Norte', 'mine', ['gold', 'silver'], (-78.52590, -3.77537), page=62, s='operator-reports', operator='Lundin Gold (100%)', owner=dict(y=2025), opened=2019,
      output=out(15.5, 't/y', 2025, 'production', 'gold in concentrate and doré', '498,315 oz'),
      status='operating', statusAsOf='2026-09',
      note="Underground gold mine in Zamora Chinchipe Province. An expansion approved on 8 December 2026 would take the mill from 5,500 to 7,000 tonnes of ore a day by early 2028 (Canadian Mining Journal, 9 December 2026). "
           f"The gold concentrate goes by truck to the port of Guayaquil. {OSM}",
      _use=[58, 60, 61, 62, 64, 65, (67, 'the way the concentrate and the doré leave the mine and where they go'), (68, 'the expansion approved in December 2026')])
E.port('guayaquil', 'Guayaquil', ['soymeal', 'steel', 'wheat', 'corn', 'cocoa', 'gold'], 'port426',
       "Ecuador's main port for containers and dry cargo. Soybean meal, steel, wheat and corn come in by it (national port authority, yearbook of 2025); "
       "cocoa and the gold concentrate of Fruta del Norte leave in containers (El Universo, 10 September 2024; Lundin Gold).",
       'ECGYE', '9451b1ea76d64fabab276479ecca66bf', (-79.91892, -2.26115), status='operating', statusAsOf='2026-12',
       _use=[70, 71, 72, 73, 77], _src=['https://lundingold.com/fruta-del-norte/operational-overview/'])
E.port('puerto-bolivar-machala', 'Puerto Bolívar (Machala)', ['copper'], 'port1028',
       "The port of the copper concentrate of the Mirador mine, at Machala: 562,089 t left by it in 2025, and bananas are its largest cargo (national port authority, yearbook of 2025).",
       'ECPBO', 'd8d5d4b054e748129c3978af54a04282', (-79.99877, -3.25929), status='operating', statusAsOf='2026-09',
       _use=[82, 83, 84, 85, 87 and (87, 'the origin of the copper concentrate and since when it comes')])
SITES = E.sites
