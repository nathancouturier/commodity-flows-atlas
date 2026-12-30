import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
T = K['Country']('TGO', 'togo')
SNPT = 'Société Nouvelle des Phosphates du Togo, SNPT (Togolese state 100%)'
T.add('hahotoe', 'Hahotoé and Kpogamé', 'mine', ['phosphate'], (1.41363, 6.36617), operator=SNPT,
      capacity=cap(2, 'Mt/y', 'phosphate rock, of the mines of Hahotoé and Akoumapé together', '2,000,000 metric tons'),
      output=out(1.5, 'Mt/y', 2024, 'production', 'phosphate rock, all Togo (central bank of West Africa, July 2026), where the USGS lists no other producer', '1,496,089 metric tons'),
      status='operating', statusAsOf='2026-11',
      note="The phosphate mines of the State company. The ore goes by a private railway of 37 km to the terminal of Kpémé, on the coast (EITI Togo, December 2025). The soft layer mined since 1961 is running out, "
           "and work has begun on a second, carbonate layer of about 2 billion tonnes (government portal, 14 September 2026). " + TOWN,
      coord='approx', _use=[4, 5, 9, (12, 'how the ore goes to the coast'), (13, 'the layers of phosphate: what is left, and what has begun')])
T.add('kpeme', 'Kpémé', 'port', ['phosphate'], (1.50228, 6.21036), page=16, s='port-authorities', operator=SNPT, owner=dict(y=2024, s='usgs-myb', url=K['myb']('togo'), read='2026-12'), locode='TGKPE', opened=1961,
      status='operating', statusAsOf='2026-09', coord='approx',
      note="The wharf of the phosphate company SNPT, a steel jetty 1,000 m long from which the ore is loaded on bulk carriers (VINCI, 28 December 2017). It handles phosphates and some other goods (Marine Insight, 8 September 2026). The plant that treats the ore stands there too (USGS Minerals Yearbook 2024). "
           "Position: the town of Kpémé (OpenStreetMap).",
      _use=[15, 16, 21, (23, 'the wharf: its length, and what it serves for'), (24, 'the largest ship it takes')], _src=['https://www.marineinsight.com/know-more/major-ports-of-togo/'])
T.add('lome-oil-depot', 'Lomé oil depot (COMPEL)', 'storage', ['refined-products'], (1.28486, 6.14398), page=42, s='public-agencies', operator='Société Togolaise de Stockage de Lomé, STSL', owner=dict(y=2026, check='who owns the tanks: another page gives them to COMPEL, a company of the State (African Sustainability Matters, 29 September 2026)'),
      capacity=fig(1.54, 'Mb', None, 'tanks for oil products, about', '244,400 cubic metres'),
      status='operating', statusAsOf='2026-11',
      note="The tanks where the fuel landed at Lomé is kept. Togo sells part of its fuel on, mostly to aircraft and ships that call in the country (central bank of West Africa, on 2024). "
           "Works whose financing was approved in September 2026 are to add 170,000 cubic metres (African Sustainability Matters, 29 September 2026). The point is the port of Lomé (OpenStreetMap); the depot is about 3.5 km from it.",
      coord='approx', _use=[41, 42, 43, 44, (45, 'where the depot lies, and how far from the port'), (46, 'the re-exports of 2024: what they were')])
SITES = T.sites
