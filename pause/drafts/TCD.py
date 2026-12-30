import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
D = K['Country']('TCD', 'chad')
STATE = 'Republic of Chad and Société des Hydrocarbures du Tchad (Chadian state, 100%)'
ATTAQA = 'https://attaqa.net/2026/02/10/%d8%a7%d9%83%d8%aa%d8%b4%d8%a7%d9%81%d8%a7%d8%aa-%d8%a7%d9%84%d9%86%d9%81%d8%b7-%d9%81%d9%8a-%d8%aa%d8%b4%d8%a7%d8%af-%d8%aa%d8%ac%d8%b0%d8%a8-%d8%b4%d8%b1%d9%83%d8%a9-%d9%83%d9%86%d8%af%d9%8a%d8%a9/'
D.add('doba', 'Doba basin (Komé, Miandoum, Bolobo)', 'field', ['crude-oil'], (16.57376, 8.58709), page=4, s='trade-press', operator=STATE, owner=D.own(1, y=2023, since='2023-05', check='which company of the state runs the fields: Société des Hydrocarbures du Tchad (Wood Mackenzie, December 2026) or Tchad Petroleum Company (Tchadinfos, January 2026)'), opened=2003,
      capacity=fig(225, 'kb/d', None, 'crude oil, of the treating plant at Komé that serves the seven fields', '225,000 barrels a day'),
      output=out(28, 'kb/d', 2023, 'production', 'crude oil, the seven fields together', '28,000 barrels a day'),
      status='operating', statusAsOf='2026-12', coord='approx',
      note="Seven oil fields worked together, in the south, where the export pipeline to Kribi in Cameroon starts. They gave 220,000 barrels a day at their peak, in 2004 (Wood Mackenzie, 24 December 2026). "
           "Chad took them over in March 2023 from Savannah Energy, which had bought them from ExxonMobil, and bought the part of Petronas in May. The point is the town of Miandoum, whose name one of the fields bears (OpenStreetMap).",
      _use=[1, 4, 5, 7, 8, (11, 'the hub of the fields, and the two other main fields'), (12, 'who bought the assets of ExxonMobil, when, and what became of them'), (13, 'when the State took over the fields')])
D.add('bongor', 'Bongor basin (Rônier, Mimosa, Baobab, Daniela)', 'field', ['crude-oil'], (17.11987, 10.11958), page=20, s='trade-press', operator='CNPC International (Chad) (CNPC companies 90%, Société des Hydrocarbures du Tchad 10%)',
      owner=D.own(16), opened=2011,
      output=out(80, 'kb/d', 2018, 'production', 'crude oil, all the fields of CNPC in Chad: close to this rate at the end of July 2018, not an average of the year', 'approaching 80,000 barrels a day'),
      status='operating', statusAsOf='2026-11', coord='approx',
      note="Oil fields of Block H; the wells of Rônier and Mimosa lie about 20 km south of the town of Bousso. They feed the refinery of Djermaya by a line of 311 km (AidData, project 72356) and, since 2014, the export pipeline at Komé (AidData, project 104629). "
           "CNPC gives its fields in Chad a capacity of 6 Mt of oil a year (Alwihda Info, 22 November 2026). The point is Rônier, one of the fields (OpenStreetMap).",
      _use=[16, 18, 19, 20, 21, (23, 'where the wells of Rônier and Mimosa lie'), (24, 'the block, and when it was awarded'), (27, 'how the oil reaches the export pipeline, and since when'), (28, 'the line to the refinery')])
D.add('badila-mangara', 'Badila and Mangara', 'field', ['crude-oil'], (16.29078, 8.35700), page=32, s='trade-press', operator='PetroChad Mangara (Perenco), with Société des Hydrocarbures du Tchad', owner=dict(y=2025, check='the shares: Perenco calls the operator its own company in full, and other pages name the State company as a partner in the fields'),
      opened=2013, output=out(18, 'kb/d', 2025, 'production', 'crude oil, "over", the rate reached by December 2025', 'over 18,000 barrels a day'),
      status='operating', statusAsOf='2025-12', coord='approx',
      note="Two oil fields in the south. Glencore stopped them in 2020; Perenco bought them, and their oil goes out again by the pipeline to Kribi since July 2022 (Wood Mackenzie, 24 September 2025). The point is the village of Bariba, also called Badila (OpenStreetMap).",
      _use=[30, 31, 32, 33, 34, 35, (37, 'how the oil of the two fields reaches the pipeline'), (38, 'the stoppage, the sale and the restart')])
D.add('benoy', 'Benoy', 'field', ['crude-oil'], (16.31844, 8.98520), page=43, s='trade-press', operator='OPIC (CPC, Taiwanese state company), operator', owner=dict(y=2026), opened=2020,
      capacity=fig(20, 'kb/d', 2024, 'crude oil, treating capacity of the four fields together', '20,000 barrels a day'),
      status='operating', statusAsOf='2026-08', coord='approx',
      note="Four oil fields in the south-west (Benoy, Mbaikoro, Mouroumar and Benoy West), whose first cargo reached Taiwan in 2020; the second phase, which doubled what they can treat, started in 2024 (Wood Mackenzie, 3 August 2026). The point is the town of Bénoye, whose name one of the fields bears (OpenStreetMap).",
      _use=[41, 43, 44, 46])
D.add('djermaya', 'Djermaya', 'refinery', ['refined-products', 'crude-oil'], (15.0931683, 12.4111761), page=49, s='trade-press', operator="Société de Raffinage de N'Djamena (CNPC 60%, Société des Hydrocarbures du Tchad 40%)", owner=D.own(48, y=2024), opened=2011,
      capacity=fig(20, 'kb/d', 2022, 'crude oil', '20,000 barrels a day'),
      status='operating', statusAsOf='2026-12',
      note="The refinery works on the oil of the Bongor basin, which comes by a line of 311 km (AidData, project 72356). It has treated about 14,000 barrels a day for years, because of the quality of the oil (Tchadinfos, 22 September 2025). "
           "It stood still for maintenance from 15 October 2026 to the end of November, and was getting back to its full rate in December (Tchadinfos, 29 November and 14 December 2026). On 16 December Chad and CNPC signed an agreement to raise the refining capacity of the country (Alwihda Info). The point is from OpenStreetMap.",
      _use=[48, 49, 51, 53, 54, 55, (57, 'the maintenance of autumn 2026: from when to when'), (58, 'the agreement of December 2026')], _src=[28])
D.add('chad-cameroon', 'Chad-Cameroon oil pipeline', 'pipeline', ['crude-oil'],
      [(16.68099, 8.49486), (15.11162, 7.25887), (13.29097, 4.92030), (9.91270, 2.94341), (9.801545, 2.922543)], page=62, s='operator-reports', cs=['TCD', 'CMR'], product='crude', length_km=1081,
      operator='TOTCO in Chad (Chadian state 100%) and COTCO in Cameroon (Chadian state 53.8%)', owner=D.own(59, y=2023), opened=2003,
      capacity=fig(250, 'kb/d', None, 'crude oil; 225,000 barrels a day in the brochure of the same company of March 2025', '250,000 barrels a day'),
      output=out(134, 'kb/d', 2025, 'throughput', 'crude oil loaded at the end of the line: 48,852,082 barrels in the year (SNH, July 2026)', '48,852,082 barrels in the year'),
      status='operating', statusAsOf='2026-12', coord='approx',
      note="The only way out for the oil of Chad: 1,081 km from the fields of the Doba basin to the terminal Komé-Kribi 1, off Kribi in Cameroon, of which 903 km in Cameroon and 12 km under the sea. "
           "Pumping stations at Komé, Dompta and Bélabo; the line is drawn straight from one to the next, then to Kribi (OpenStreetMap) and the terminal (MarineLink).",
      _use=[59, 62, 63, 64, 67, 68, 69, (71, 'the length of the pipeline, by country and at sea')])
SITES = D.sites
