import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
I = K['Country']('ISL', 'iceland')
FAX = 'Faxaflóahafnir (Associated Icelandic Ports)'
I.add('fjardaal', 'Fjarðaál', 'smelter', ['aluminium'], (-14.10847, 65.03203), page=2, s='operator-reports', operator='Alcoa (100%)', owner=dict(y=2025), opened=2007,
      capacity=fig(351, 'kt/y', 2025, 'aluminium, nameplate capacity on 31 December 2025', '351 thousand metric tons'),
      output=out(351, 'kt/y', 2025, 'production', 'aluminium (community report of the smelter for 2025)', '351,059 metric tons'),
      status='operating', statusAsOf='2026-10',
      note=f"Aluminium smelter at Reyðarfjörður, on the east coast. Its alumina of 2025 came from two companies of the Alcoa group, and lands at the port of Mjóeyri beside it (community reports for 2024 and 2025). {OSM}",
      _use=[1, 2, 3, 5, 6, 7, (8, 'where its alumina of 2025 came from')])
I.add('nordural-grundartangi', 'Norðurál (Grundartangi)', 'smelter', ['aluminium'], (-21.78263, 64.36175), page=13, s='operator-reports', operator='Century Aluminum (100%)', owner=dict(y=2025), opened=1998,
      capacity=fig(320, 'kt/y', 2025, 'aluminium, about, an estimate of the owner from design and past results; the USGS lists 350,000 t for 2024', '320,000 tonnes'),
      output=out(260, 'kt/y', 2025, 'production', 'aluminium, in the year when one of the two potlines stopped (green accounts of the smelter for 2025); 308,355 t in 2024', '260,158 metric tons'),
      status='operating', statusAsOf='2026-11', statusNote='One of the two potlines at reduced current until new transformers are in place, expected in the first quarter of 2027 (Century Aluminum, 5 November 2026)',
      note=f"Aluminium smelter on Hvalfjörður. A serious electrical failure stopped its potline 2 on 21 October 2025; the restart began at the end of April 2026 (Icelandic Environment and Energy Agency, 1 June 2026). {OSM}",
      _use=[12, 13, 14, 15, 16, 17, 18, (19, 'the stoppage of October 2025 and the restart'), (20, 'the production of the third quarter of 2026'), (21, 'the current on potline 2 and the new transformers')])
I.add('isal-straumsvik', 'ISAL (Straumsvík)', 'smelter', ['aluminium'], (-22.0261, 64.0464), page=26, s='operator-reports', operator='Rio Tinto (100%)', owner=I.own(23, s='operator-reports', y=2026), opened=1969,
      capacity=cap(212, 'kt/y', 'aluminium', '212,000 metric tons', est=True, extra=' (USGS Minerals Yearbook 2024)'),
      output=out(202.5, 'kt/y', 2025, 'production', 'aluminium', '202,500 metric tons'),
      status='operating', statusAsOf='2026-09',
      note="Aluminium smelter near Hafnarfjörður, the first of the country (Wood Mackenzie, 8 December 2025). It made 157,000 t in the first nine months of 2026, against 150,000 t in the same months of 2025 "
           "(Rio Tinto, 14 October 2026). The point is from the emissions ledger of the smelter.",
      _use=[23, 25, 26, 28, 29, 30, (31, 'the production of the first nine months of 2026 and of 2025')])
I.add('elkem-iceland', 'Elkem Iceland (Grundartangi)', 'smelter', ['ferro-alloys'], (-21.78322, 64.35993), page=37, s='public-agencies', operator='Elkem (100%)', owner=dict(y=2024, s='usgs-myb', url=K['myb']('iceland'), read='2026-12'), opened=1979,
      capacity=fig(120, 'kt/y', None, 'ferro-silicon (Elkem, 22 October 2026)', '120,000 metric tons'),
      output=out(105, 'kt/y', 2025, 'production', 'ferro-silicon with 75% silicon', '104,800 metric tons'),
      status='operating', statusAsOf='2026-10',
      note="The country's ferro-silicon plant, with three furnaces, beside the Norðurál smelter. The largest furnace was to stop in the summer of 2026, because of the European Union's safeguard on ferro-alloys "
           f"(Vísir, 8 June 2026). Elkem was looking at a sale of the plant in July 2026 (Elkem, 10 July 2026). {OSM}",
      _use=[(34, 'what the owner intends to do with the Icelandic plant'), 35, 37, 39, 40, 41, (42, 'the furnaces: how many, which one is stopped, when and why'), (44, 'the safeguard of the European Union on ferro-alloys')])
I.add('grundartangi', 'Grundartangi', 'port', ['aluminium', 'bauxite', 'ferro-alloys'], (-21.78413, 64.36016), page=51, s='public-agencies', operator=FAX, owner=I.own(48, s='port-authorities', y=2026), locode='ISGRT',
      output=out(1.38, 'Mt/y', 2025, 'throughput', 'total goods, in and out', '1,378,463 metric tons'),
      status='operating', statusAsOf='2026-12', coord='approx',
      note="The port of the Norðurál smelter, whose alumina is landed there, and of the Elkem ferro-silicon plant, on Hvalfjörður (Verkís, 4 August 2026; port guide of September 2026). "
           "Position: the locality of Grundartangi (OpenStreetMap).",
      _use=[48, 49, 50, 51, 54, 55, (57, 'the quay for bulk ships: its length and depth')])
I.add('mjoeyri', 'Mjóeyri (Reyðarfjörður)', 'port', ['aluminium', 'bauxite'], (-14.11180, 65.02831), page=62, s='public-agencies', operator='Fjarðabyggðarhafnir (municipality of Fjarðabyggð)', owner=I.own(58, s='port-authorities', y=2022),
      output=out(1.38, 'Mt/y', 2025, 'throughput', 'total goods, in and out, all quays of Reyðarfjörður', '1,382,750 metric tons'),
      status='operating', statusAsOf='2026-11', coord='approx',
      note="The port of the Fjarðaál smelter: alumina comes in, aluminium leaves (Alcoa Fjarðaál, community report for 2024; plan of the port area, June 2022). Position: the port area of Mjóeyri (OpenStreetMap).",
      _use=[58, 59, 60, 62, 65])
I.add('straumsvik', 'Straumsvík', 'port', ['aluminium', 'bauxite'], (-22.04427, 64.04346), page=72, s='public-agencies', operator='Hafnarfjarðarhöfn (port of Hafnarfjörður)', owner=I.own(69, s='port-authorities', y=2025, check='the port of Hafnarfjörður counts the harbour in its own traffic, but the page does not name the owner'), opened=1969,
      output=out(0.754, 'Mt/y', 2025, 'throughput', 'total goods, in and out', '754,152 metric tons'),
      status='operating', statusAsOf='2026-02', coord='approx',
      note="The port of the ISAL smelter: alumina comes in, aluminium leaves (MarineLink, read in December 2026). Position: the bay of Straumsvík (OpenStreetMap).",
      _use=[69, 70, 72, 75, 76, 77])
I.port('reykjavik', 'Reykjavík', ['refined-products'], 'port1098',
       "Sundahöfn is the largest import port of the country (Faxaflóahafnir, read in December 2026); the oil quay, at Örfirisey beside the Old Harbour, has tanks for 175,000 cubic metres (port guide of September 2026).",
       'ISREY', '3de889e9a17c4aa78a5fb2b435a828a9', (-21.84321, 64.16373), page=81, s='public-agencies', operator=FAX, owner=I.own(79, s='port-authorities', y=2026),
       output=out(1.71, 'Mt/y', 2025, 'throughput', 'total goods, in and out', '1,706,163 metric tons'), status='operating', statusAsOf='2026-12',
       _use=[79, 80, 81, 84, 85, 86, (87, 'the oil quay: where it is, and its tanks'), (88, 'which port is the largest import port')])
SITES = I.sites
