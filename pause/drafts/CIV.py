import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
C = K['Country']('CIV', 'cote-d-ivoire')
DGBF = 'Ivorian directorate of the budget, October 2025'
C.add('baleine', 'Baleine', 'field', ['crude-oil', 'natural-gas'], (-4.0, 4.7), page=2, s='operator-reports', operator='Eni 37.25%, Vitol 30%, Petroci 22.75%, Socar 10%', owner=dict(y=2026, since='2026-09'), opened=2023,
      capacity=fig(150, 'kb/d', 2029, 'crude oil, the output expected after phase 3, which was decided in May 2026 (Eni, 25 May 2026) and is to give it from 2029 (government portal, 13 November 2025)', '150,000 barrels a day', planned=True),
      output=out(57, 'kb/d', 2026, 'production', 'crude oil, "over", the rate stated in September 2026', 'over 57,000 barrels a day'),
      status='operating', statusAsOf='2026-09',
      note="The country's largest oil field, offshore, in production since August 2023: 22,100 barrels a day on average in 2024 (government portal, 13 November 2025). All its gas is to go to the domestic market (Eni, 25 May 2026). The point is schematic: the discovery lies about 60 km off the coast (Eni, 1 September 2021), and no page read gives its coordinates.",
      coord='approx', _use=[1, 2, 4, 5, 7, 8, (9, 'where the discovery lies'), (10, 'where the gas goes')])
C.add('baobab', 'Baobab (block CI-40)', 'field', ['crude-oil'], (-4.55, 4.9667), page=15, s='public-agencies', operator='Canadian Natural (operator 57.6%, Vaalco 27.4%, Petroci 15%)', owner=C.own(14, y=2026), opened=2005,
      output=out(15.5, 'kb/d', 2024, 'production', 'crude oil, average of the year', '5,684,736 barrels in the year'),
      status='operating', statusAsOf='2026-12',
      note="Offshore field. It gave no oil from January 2025 to June 2026: its production ship was away for a refit of nine months in Dubai (energy-pedia, 9 June 2026; Vaalco Energy, 5 November 2026). "
           "The point is the production ship Baobab Ivoirien (Voyage Radar, read in December 2026).",
      _use=[14, 15, 18, 19, 20, (21, 'the stoppage of the field and the refit of its production ship'), (22, 'the return of the production')])
C.add('abidjan-sir', 'Abidjan (SIR)', 'refinery', ['refined-products', 'crude-oil'], (-3.99271, 5.25926), page=28, s='operator-reports',
      operator="Société Ivoirienne de Raffinage, SIR (Petroci 45.74%, Sahara 27.33%, Sonangol 20%, Burkina Faso 5.39%, Ivorian state 1.54%)", owner=C.own(25, s='operator-reports', check='whether Sahara holds 27.33%, as the company writes, or 6.98% beside Total Côte d\'Ivoire with 20.35% (annex to the State budget for 2026, on 2024)'), opened=1965,
      capacity=fig(150, 'kb/d', None, f'crude oil, computed from two distillation units of 75,000 barrels a day; the 5.4 Mt treated in 2024 were 74% of the capacity of the refinery ({DGBF}), which fits; the press writes that it runs at 80,000 barrels a day (Energy News Network, 10 August 2026)', 'two units of 75,000 barrels a day'),
      status='operating', statusAsOf='2026-08',
      note=f"It stands at Vridi, in the port area of Abidjan. It treated 5.4 Mt of crude oil in 2024, and 42% of what it sold left the country ({DGBF}). {OSM}",
      _use=[25, 27, 28, 31, 32, 33, 30, (34, 'how much of the products was sold in the country')])
C.add('foungbesso-moyango', 'Foungbesso and Moyango', 'mine', ['nickel'], (-7.67642, 7.94833), page=40, s='public-agencies',
      operator='Compagnie Minière du Bafing (Polynickel, of the CoreX group, 70%; Ivorian state and SODEMI, the rest)', owner=C.own(38, s='public-agencies', y=2026), opened=2018,
      output=out(1.48, 'Mt/y', 2024, 'production', 'nickel ore; 1.36 Mt exported; wet or dry not stated', '1.48 million metric tons'),
      status='operating', statusAsOf='2026-06',
      note="Two open pits in the region of Bafing. The ore goes by truck over about 500 km to the port of San Pedro (project summary of the European Bank for Reconstruction and Development, June 2026). In June 2026 the government approved a rise of the State's share from 10% to 25%, beside the 5% of SODEMI (incotedivoire.net, on the council of ministers of 3 June 2026). " + TOWN.replace('town, locality or area', 'village'),
      coord='approx', _use=[38, 39, 40, 41, 42, 43, (45, 'how the ore leaves the mine, and for which port'), (46, 'the port of the nickel exports')])
C.add('lauzoua', 'Lauzoua', 'mine', ['manganese'], (-5.31013, 5.20327), page=83, s='public-agencies',
      operator='Compagnie Minière du Littoral (SODEMI 51%, China Geological and Mining Corporation 39%, Ivorian state 10%)', owner=dict(y=2024), opened=2012,
      output=out(474, 'kt/y', 2024, 'production', 'manganese ore; 506,408 t exported', '473,845 metric tons'),
      status='operating', statusAsOf='2025-01',
      note="The country's largest manganese mine: 57% of its ore in 2024. The ore goes by truck to the ports of San Pedro and Abidjan (Koaci, 10 January 2025). " + TOWN.replace('town, locality or area', 'village'),
      coord='approx', _use=[82, 83, 84, 87, 88, (90, 'the ports to which the ore goes'), (92, 'the share of this company in the manganese ore of the country')])
C.add('ity', 'Ity', 'mine', ['gold'], (-8.11555, 6.85308), page=50, s='operator-reports', operator='Endeavour Mining (85%, Ivorian state 10%, SODEMI 5%)', owner=C.own(49, s='operator-reports'), opened=1991,
      output=out(9.91, 't/y', 2025, 'production', 'gold, whole mine', '318,659 oz'),
      status='operating', statusAsOf='2026-11',
      note=f"Gold mine in the west: 218,000 ounces in the first nine months of 2026, against 245,000 in those of 2025 (Endeavour Mining, 12 November 2026). {OSM}",
      _use=[49, 50, 53, 54, 55, (56, 'the gold of the first nine months of 2026 and of 2025')])
C.add('yaoure', 'Yaouré', 'mine', ['gold'], (-5.51477, 7.02525), page=61, s='operator-reports', operator='Perseus Mining (90%, Ivorian state 10%)', owner=C.own(59, s='public-agencies', y=2024), opened=2020,
      output=out(7.05, 't/y', 2025, 'production', 'gold, the whole mine: the ore treated, its grade and the share recovered in the same table give this figure', '226,532 oz'),
      status='operating', statusAsOf='2026-10',
      note="Gold mine in the centre of the country, about 40 km north-west of Yamoussoukro. An underground mine adds to its open pits, in commercial production since 1 July 2026 (Perseus Mining, 27 October 2026). "
           "The point is a station for measuring noise on the mine site, from the impact study of 2018.",
      _use=[59, 60, 61, 65, 66, 67, (68, 'where the mine lies'), (69, 'the underground mine')])
C.port('san-pedro', 'San Pedro', ['nickel', 'manganese', 'cocoa', 'coffee', 'palm-oil', 'cotton', 'lithium', 'iron-ore'], 'port1146',
       "The port of the ores and of the cocoa: 1.55 Mt of ores, 0.80 Mt of rubber and 0.73 Mt of coffee and cocoa left by it in 2025 (port authority, July 2026). Spodumene goes out by it too, and iron ore of Mali and Guinea (Dry Cargo International, 19 March 2026).",
       'CISPY', '3e1f5b2c974b4eee90de1d75c14b15b0', (-6.61865, 4.74474), page=97, s='port-authorities', operator='Port Autonome de San Pedro (Ivorian state 100%)', owner=C.own(93, s='public-agencies', y=2024),
       output=out(7.77, 'Mt/y', 2025, 'throughput', 'total goods, in and out, with transit and transhipment', '7,768,858 metric tons'),
       status='operating', statusAsOf='2026-05', _use=[93, 94, 95, 96, 97, 99, 100, 103])
SITES = C.sites
