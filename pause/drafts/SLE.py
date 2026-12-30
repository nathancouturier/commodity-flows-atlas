import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
L = K['Country']('SLE', 'sierra-leone')
SLEITI = 'EITI report of 30 December 2024'
L.add('tonkolili', 'Tonkolili', 'mine', ['iron-ore'], (-11.70637, 8.98712), operator='Tonkolili Iron Ore (Leone Rock Metal Group 100%)', opened=2011,
      capacity=cap(20, 'Mt/y', 'iron ore', '20,000,000 metric tons'),
      output=out(7.66, 'Mt/y', 2023, 'production', f'iron ore, wet tonnes, declared by the company; 7.29 Mt according to the National Minerals Agency ({SLEITI})', '7,660,606 wet metric tons'),
      status='operating', statusAsOf='2026-08',
      note="Iron ore mine whose company, named Kingho Mining in the EITI report of 30 December 2024, made half of the value of the country's mineral exports in 2023. The ore goes by a railway of about 192 km to the port of Pepel (Sierraloaded, 28 August 2026). "
           "A plant that enriches the ore can treat 20 Mt of raw ore a year since its second phase started on 29 April 2026 (Shanghai Metals Market, 11 May 2026); once complete, it is to treat 30 Mt a year for 10 Mt of concentrate (Metso, 22 December 2025). " + OSM,
      _use=[2, 3, 4, 6, 7, 8, (14, 'the share of this mine in the mineral exports of the country'), (15, 'how the ore goes to the port')])
L.add('marampa', 'Marampa', 'mine', ['iron-ore'], (-12.50229, 8.67779), page=20, s='operator-reports', operator='Marampa Mines (Gerald Group 90%, Government of Sierra Leone 10%)', owner=L.own(19, y=2026), opened=1933,
      capacity=fig(3.75, 'Mt/y', 2025, 'iron ore concentrate, dry tonnes; not reached in a steady way', '3.75 million dry metric tonnes'),
      output=out(2.87, 'Mt/y', 2023, 'production', f'iron ore concentrate, dry tonnes, declared by the company ({SLEITI})', '2,869,464 dry metric tons'),
      status='suspended', statusAsOf='2026-10', statusNote='Suspended for a time because of financial difficulties (The Patriotic Vanguard, 8 November 2026); the company names the cost of freight and fuel and the iron ore market (AYV News, 4 November 2026)',
      note="Open-pit iron ore mine at Lunsar. When it works, its concentrate goes by road to a river terminal 45 km to the west, then by river ship to ocean ships in the harbour of Freetown (Gerald Group, report for 2025). "
           "The point is the power plant of the mine (OpenStreetMap).",
      _use=[19, 20, 22, 23, 24, (27, 'the causes of the stoppage, and a restart'), (29, 'whether the mine reached its target'), (32, 'the way of the ore from the mine to the ocean ship')])
L.port('freetown', 'Freetown', ['rice', 'wheat', 'palm-oil', 'refined-products', 'iron-ore', 'bauxite'], 'port360',
       "The bulk quay, under a concession signed by the Ports and Harbours Authority (Forum News, 9 June 2025), handles rice, wheat and palm oil, bauxite and iron ore (The Calabash, 14 April 2022); petrol is landed at Kissy, in the east of the city (The Calabash, 27 May 2024). "
       "The concentrate of the Marampa mine is loaded on ocean ships in the harbour (Gerald Group, report for 2025).",
       'SLFNA', '694a78a2d27a4674a3f5834915fcdf57', (-13.20187, 8.48664),
       status='operating', statusAsOf='2026-11', _use=[89, 92, 93, 94, 96])
L.add('pepel', 'Pepel', 'port', ['iron-ore'], (-13.05531, 8.58672), page=36, s='trade-press', operator='Kingho Railway and Port Company, of the Leone Rock Metal Group, on lease from the State', owner=L.own(35, s='public-agencies', y=2023, since='2021-01'), locode='SLPEP',
      capacity=fig(30, 'Mt/y', None, 'iron ore, loading capacity after works by the company (Sierraloaded, 16 April 2025)', '30 million metric tons a year'),
      status='operating', statusAsOf='2026-08', coord='approx',
      note="The port of the Tonkolili mine, at the end of its railway. The lease runs until January 2027 and can be extended (EITI report of 30 December 2024). Position: the town of Pepel (OpenStreetMap).",
      _use=[35, 36, 37, 39, (42, 'the lease: until when, and can it be extended')])
L.add('sierra-minerals', 'Sierra Minerals (Gondama)', 'mine', ['bauxite'], (-12.19220, 7.90037), operator='Sierra Mineral Holdings I (SMHL)',
      owner=L.own(72, y=2025, check='who owns the company: the USGS still names Vimetco for 2024, but Alro, of the same group, sold it on 1 September 2023, to a buyer that the pages read do not name'),
      capacity=cap(2, 'Mt/y', 'bauxite, one figure for the mine and the plant', '2,000,000 metric tons'),
      output=out(0.91, 'Mt/y', 2022, 'production', 'bauxite; wet or dry not stated (Economica.net, 10 July 2023)', '910,344 metric tons'),
      status='operating', statusAsOf='2025-08',
      note="Bauxite mine in the south, mostly in the district of Moyamba. It stood still for more than six months, then started again in January 2025 (Sierra Mineral Holdings, 21 January 2025). Barges take the bauxite from Nitti to ships at a buoy 32 nautical miles off the coast "
           "(Africa Outlook, 26 August 2025). The mine works at Gondama; the point is the town of Mokanji (OpenStreetMap), in the same district, where the company has begun a new site.",
      coord='approx', _use=[67, 68, 70, 72, (74, 'the stoppage of 2024 and the restart'), (82, 'where the mining lease lies'), (83, 'how the bauxite is loaded on ships')])
L.add('port-loko', 'Port Loko', 'mine', ['bauxite'], (-12.78542, 8.76467), page=49, s='trade-press', operator='CTC Mining (MM Mining 48%, CTC Enerji Madencilik 43%, Baometal 9%)', owner=L.own(47, s='public-agencies', y=2023),
      status='suspended', statusAsOf='2026-04', statusNote='Mining halted because of the market; the company expects to start again when it allows (The Calabash, 3 July 2026)',
      note="Bauxite mine whose first ore had gone to the port of Pepel by April 2023 (Sierraloaded, 25 April 2023). Since May 2025 the group has a port of its own in Maforki, with a haul road of 32 km (The Calabash, 12 May 2025). China took in 1.04 Mt of bauxite from Sierra Leone between January and May 2026 "
           "(Shanghai Metals Market, 8 July 2026). " + TOWN,
      coord='approx', _use=[47, 48, 49, (56, 'the bauxite that China bought from Sierra Leone'), (65, 'the port: where it stands, and how the ore reaches it')])
SITES = L.sites
