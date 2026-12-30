import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, PW, cap, fig, out = K['OSM'], K['TOWN'], K['PW'], K['cap'], K['fig'], K['out']
B = K['Country']('LBR', 'liberia')
NPA = 'National Port Authority of Liberia (Liberian state)'
B.add('tokadeh-yekepa', 'Mount Tokadeh and Mount Gangra (Yekepa)', 'mine', ['iron-ore'], (-8.67267, 7.45249), page=4, s='trade-press',
      operator='ArcelorMittal Liberia (ArcelorMittal 85%, Government of Liberia 15%)', owner=dict(y=2024, s='usgs-myb', url=K['myb']('liberia'), read='2026-12'), opened=2011,
      capacity=fig(20, 'Mt/y', 2026, 'iron ore products, design; the rate was expected to be reached in the last quarter of 2026 (SteelOrbis, 5 November 2026)', '20 million tonnes a year', planned=True),
      output=out(9.7, 'Mt/y', 2025, 'production', 'iron ore, all the mines of ArcelorMittal in Liberia; whole output or its share, wet or dry: not stated', '9.7 million tonnes'),
      status='operating', statusAsOf='2026-11',
      note="Iron ore mines in Nimba County. The ore goes 250 km by rail to the port of Buchanan; ArcelorMittal makes about 90% of the country's iron ore exports (FrontPageAfrica, 20 October 2026). A plant at Yekepa has made a richer concentrate since 2025. "
           "About 16 Mt were expected to be shipped in 2026, fewer than planned because of the rains (SteelOrbis, 5 November 2026). " + OSM,
      _use=[1, 2, 4, 7, 8, (10, 'the shipments expected for 2026, and why they changed'), (12, 'the new concentrator: where, and when it was to open'), (15, 'how the ore goes to the port'), (17, 'the share of the company in the iron ore exports of the country')])
B.port('buchanan', 'Buchanan', ['iron-ore', 'palm-oil', 'refined-products'], 'port181',
       "The iron ore port of ArcelorMittal, at the end of its railway: it was built for iron ore in 1960. The port handled 7.19 Mt in the first half of 2026, 7.14 Mt of it exports (National Port Authority).",
       'LRUCN', '2a2a020c4c2c47ce9ed89c4dd0cb2524', (-10.0441, 5.86564), page=22, s='port-authorities', operator=NPA, owner=B.own(20, s='port-authorities', y=2025), opened=1960,
       output=out(3.44, 'Mt/y', 2024, 'exports', 'iron ore; wet or dry not stated (National Port Authority, report of 15 February 2025)', '3.44 million metric tons'),
       status='operating', statusAsOf='2026-09', _use=[20, 22, 24, 26, 27, (29, 'the cargo of the first half of 2026')])
B.port('monrovia', 'Monrovia (Freeport)', ['iron-ore', 'rice', 'refined-products', 'wheat', 'palm-oil'], 'port762',
       "The largest port of the country. The iron ore of the Bong mine comes to it by rail (FrontPageAfrica, 17 December 2026): it shipped 700,997 t of iron ore in 2024 (National Port Authority). Rice, wheat and oil products are landed there.",
       'LRMLW', 'fd600df9969f4f51a49c572692a095b7', (-10.79403, 6.34198), page=37, s='port-authorities', operator=NPA, owner=B.own(35, s='port-authorities', y=2025),
       output=out(4.15, 'Mt/y', 2024, 'throughput', 'total cargo, in and out (National Port Authority, report of 15 February 2025)', '4,152,143.99 metric tons'),
       status='operating', statusAsOf='2026-09', _use=[35, 37, 38, 39, 41, (44, 'the iron ore shipped from the port in 2023 and 2024'), (46, 'the pier that handles iron ore'), (48, 'who built the port, and its rank in the country')])
B.add('bong-mines', 'Bong', 'mine', ['iron-ore'], (-10.33474, 6.81799), operator='China Union Investment (Liberia) Bong Mines', opened=1965,
      capacity=cap(1, 'Mt/y', 'iron ore, gross weight', '1,000,000 metric tons', est=True),
      status='operating', statusAsOf='2026-12', statusNote='Working again after a riot over a labour dispute in December 2026 (FrontPageAfrica, 17 December 2026)',
      note="Iron ore mine first worked from 1965 to 1990. China Union took it over in 2008 and shipped its first ore in 2014 (Ecofin Agency, 2 February 2026). The ore goes by rail to the port of Monrovia. " + OSM,
      _use=[50, 51, 52, 53, (55, 'how the ore goes to the port, and what happened in December 2026'), (56, 'who took over the mine, and when the first ore left')])
B.add('bomi-hills', 'Bomi Hills', 'mine', ['iron-ore'], (-10.82105, 6.89975), page=61, s='public-agencies', operator='Western Cluster (Vedanta 100%)', owner=B.own(60, s='operator-reports', y=2026), opened=2022,
      output=out(0.41, 'Mt/y', 2023, 'exports', 'iron ore, dry tonnes, according to the ministry of mines', '413,421 dry metric tons'),
      status='suspended', statusAsOf='2024-09', statusNote='Stopped in September 2024: too much waste rock, poorer ore and transport (Vedanta, accounts to March 2026)',
      note="Iron ore mine north-west of Monrovia, whose ore went by road to the port of Monrovia. Vedanta wrote off 136 million dollars on it in its accounts to March 2026. " + OSM,
      _use=[60, 61, 62, 63, 64, (66, 'the reasons of the stoppage'), (67, 'the sum written off'), (68, 'the way the ore went')])
B.add('new-liberty', 'New Liberty', 'mine', ['gold'], (-11.14009, 6.99859), page=71, s='public-agencies', operator='Bea Mountain Mining (Avesoro Resources)', owner=B.own(69, y=2026, check='the share of the State: 10% for the USGS (2024), 5% in the press (FrontPageAfrica, 20 October 2026)'), opened=2015,
      capacity=dict(v=10.9, u='t/y', y=2025, n='gold, about, with the satellite mines (FrontPageAfrica, 16 April 2026); the USGS estimates 4 t for 2024', orig='about 350,000 oz'),
      output=out(12.1, 't/y', 2023, 'exports', 'gold, whole company, according to the ministry of mines', '12,146 kg'),
      status='operating', statusAsOf='2026-10',
      note="The largest gold producer of the country (FrontPageAfrica, 20 October 2026). Its plant also treats the ore of the company's other mines nearby; mining at New Liberty itself went underground in 2022 (Mining Data Online). " + OSM,
      _use=[69, 70, 71, 73, 74, (79, 'which ore the plant treats'), (80, 'the open pits, and the mine since'), 72])
SITES = B.sites
