import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
B = K['Country']('BOL', 'bolivia')
COMIBOL = 'Corporación Minera de Bolivia, COMIBOL (Bolivian state 100%)'
GTB = 'https://www.gastransboliviano.com.bo/estacion-'
B.add('san-cristobal', 'San Cristóbal', 'mine', ['zinc', 'lead', 'silver'], (-67.209, -21.0937), page=6, s='operator-reports', operator='San Cristobal Mining (100%)', owner=dict(y=2026, since='2023-02'), opened=2007,
      capacity=dict(v=270, u='kt/y', y=2024, n='zinc in concentrate, estimated annual capacity, basis not stated (USGS Minerals Yearbook 2024); the plant can treat 52,000 t of ore a day, as the company writes', orig='270,000 metric tons'),
      output=out(184, 'kt/y', 2025, 'production', 'zinc in concentrate, about; 50,000 t of lead and 547 t of silver besides', '184,000 metric tons'),
      status='operating', statusAsOf='2026-08',
      note="Zinc, lead and silver mine in the south of the department of Potosí. The company shipped 437,303 t of concentrates in 2025 (Correo del Sur, 8 July 2026). An incident at the port of Mejillones, in Chile, had left it 348 days without port work (Correo del Sur, 2 June 2025). "
           "Coordinates and date of the purchase from Sumitomo: Wikipedia, San Cristóbal mine.",
      _use=[1, 2, 6, 7, 8, 12, 13, 14, (15, 'the concentrates that the mine shipped in 2025'), (16, 'the port of the mine, and what happened there'), (17, 'when the present owner bought the mine')],
      _ask=[('https://news.metal.com/newscontent/104072505-labrador-gold-invests-141m-in-bolivian-silver-zinc-lead-mine-operator', 'San Cristóbal: which output of zinc, lead and silver does the page give for 2025, and in which form is it counted (metal, concentrate, ore)?', 'the same figures as the company, called zinc metal and lead metal')])
B.add('bolivar', 'Bolívar', 'mine', ['zinc', 'silver', 'lead'], (-66.84097, -18.47857), page=23, s='operator-reports', operator='Minera Illapa (Santacruz Silver Mining 100%)', owner=B.own(20, s='operator-reports', y=2026),
      capacity=fig(0.4, 'Mt/y', None, 'zinc, silver and lead ore treated, about', 'about 1,100 tonnes a day'),
      output=out(14.4, 'kt/y', 2025, 'production', 'zinc in concentrate, whole mine; 33 t of silver and 674 t of lead besides; 19,395 t of zinc in 2024, before the flood', '14,367 tonnes'),
      status='operating', statusAsOf='2026-10',
      note="Mine in the municipality of Antequera, department of Oruro. A flood in May 2025 cut its output; the last flooded parts were to be won back by the end of 2026 (Santacruz Silver, 21 October 2026). The state corporation COMIBOL takes 55% of the net profits of this mine and of Porco, under an agreement renewed until June 2043 (Santacruz Silver, 24 December 2026). "
           "The concentrates go by rail to a warehouse near Antofagasta, in Chile. " + TOWN,
      coord='approx', _use=[20, 21, 22, 23, 24, 26, 27, (28, 'where the mine lies'), (30, 'the agreement with the state corporation: which mines, how long'), (31, 'the flood, and the recovery'), (32, 'how the concentrates leave the mine, and where they go')])
B.add('san-vicente', 'San Vicente', 'mine', ['silver', 'zinc', 'lead'], (-66.31815, -21.27072), page=41, s='operator-reports', operator='Pan American Silver (95%, COMIBOL 5%)', owner=dict(y=2024, s='usgs-myb', url=K['myb']('bolivia'), read='2026-12'), opened=2009,
      capacity=dict(v=140, u='t/y', y=2024, n='silver in concentrate, estimated annual capacity, basis not stated (USGS Minerals Yearbook 2024)', orig='140 metric tons'),
      output=out(91.1, 't/y', 2025, 'production', 'silver, share only: the 95% of Pan American Silver', '2.93 million ounces'),
      status='operating', statusAsOf='2026-09',
      note="Silver mine 102 km south-east of Uyuni (Mining Data Online, read in December 2026). In 2024 it gave 96.7 t of silver, 9,600 t of zinc and 900 t of lead; whole mine or share not stated (USGS Minerals Yearbook 2024). " + OSM,
      _use=[41, 44, 45, 46, (47, 'where the mine lies'), 38])
B.add('huanuni', 'Huanuni', 'mine', ['tin'], (-66.83468, -18.28578), page=53, s='operator-reports', operator=COMIBOL, owner=dict(y=2024, s='usgs-myb', url=K['myb']('bolivia'), read='2026-12'),
      capacity=dict(v=10, u='kt/y', y=2024, n='tin in concentrate, estimated annual capacity, basis not stated (USGS Minerals Yearbook 2024)', orig='10,000 metric tons'),
      output=out(7.96, 'kt/y', 2025, 'production', 'tin in concentrate; 9,102 t in 2024 (Ministry of Mining, account for 2025)', '7,961.38 fine metric tons'),
      status='operating', statusAsOf='2026-11',
      note="Tin mine of the State, run by the company Empresa Minera Huanuni. The mines of Huanuni and Colquiri give 95% of the concentrates of the smelter of Vinto (Empresa Metalúrgica Vinto, read in December 2026). " + TOWN,
      coord='approx', _use=[51, 53, 54, 55, (84, 'where the concentrates of the smelter come from')])
B.add('colquiri', 'Colquiri', 'mine', ['tin', 'zinc'], (-67.12490, -17.39188), page=63, s='operator-reports', operator=COMIBOL, owner=dict(y=2024, s='usgs-myb', url=K['myb']('bolivia'), read='2026-12'),
      output=out(3.02, 'kt/y', 2025, 'production', 'tin in concentrate; 7,969 t of zinc in concentrate besides', '3,021 fine metric tons'),
      status='operating', statusAsOf='2026-07',
      note="Tin and zinc mine of the State, which took it back in June 2012, run by the company Empresa Minera Colquiri. Its zinc concentrate is sold abroad, because the State has no plant to treat it (Correo del Sur, 5 July 2026). A new concentrator of 2,000 t of ore a day was to start in 2026 (Ministry of Mining, first account for 2026). " + TOWN,
      coord='approx', _use=[62, 63, 64, 67, (70, 'what becomes of the zinc concentrate, and why'), (72, 'the new concentrator: its size, and when it is to start'), (73, 'when the State took the mine back')])
B.add('vinto', 'Vinto', 'smelter', ['tin'], (-67.03735, -17.97826), page=76, s='public-agencies', operator='Empresa Metalúrgica Vinto (Bolivian state 100%)', owner=dict(y=2024, s='usgs-myb', url=K['myb']('bolivia'), read='2026-12'), opened=1971,
      capacity=fig(16, 'kt/y', 2025, 'tin metal, installed', '16,000 fine metric tons'),
      output=out(10.6, 'kt/y', 2025, 'production', 'tin metal; 10,443 t exported', '10,643.51 fine metric tons'),
      status='operating', statusAsOf='2026-07',
      note="Tin smelter of the State near Oruro, which treats the concentrates of Huanuni and Colquiri above all. In 2025 it made 1,955 t less than planned, for want of concentrates (Ministry of Mining, account for 2025). " + OSM,
      _use=[76, 78, 80, 81, 82, 84, (86, 'the metal made in 2025 against the plan, and why')])
B.add('margarita-huacaya', 'Margarita and Huacaya', 'field', ['natural-gas'], (-63.75982, -21.25197), page=90, s='trade-press', operator='Repsol (operator 37.5%, Shell 37.5%, PAE E&P Bolivia 25%)', owner=B.own(87, s='operator-reports', y=2025), opened=2004,
      capacity=fig(6.56, 'bcm/y', 2017, 'natural gas that the plant of Margarita can treat (national hydrocarbons agency, report for 2017)', '635 million cubic feet a day'),
      output=out(3.1, 'bcm/y', 2025, 'production', "natural gas, the rate of June 2025, not a year's total", '8.50 million cubic metres a day'),
      status='operating', statusAsOf='2026-12',
      note="Gas field of the south-east, the largest of the country in March 2026, at about 8 million cubic metres a day after a peak of 19 million in 2015 (Correo del Sur, 2 March 2026). Water is flooding its wells (Correo del Sur, 1 December 2026). The point is Campo Margarita (OpenStreetMap).",
      _use=[87, 88, 90, 91, 92, (96, 'the present output and the peak of the field, and its rank')])
B.add('sabalo', 'Sábalo', 'field', ['natural-gas'], (-63.47226, -21.25890), page=101, s='trade-press', operator='Petrobras (operator 35%, YPFB Andina 50%, TotalEnergies 15%)', owner=B.own(98, s='operator-reports', y=2025), opened=2003,
      capacity=fig(7.7, 'bcm/y', 2017, 'natural gas that the plant of Sábalo can treat (national hydrocarbons agency, report for 2017, which also prints 780 million cubic feet a day)', '745 million cubic feet a day'),
      output=out(1.77, 'bcm/y', 2025, 'production', "natural gas, the rate of June 2025, not a year's total", '4.85 million cubic metres a day'),
      status='operating', statusAsOf='2026-07',
      note="Gas field of the San Antonio block, which gave 18 million cubic metres a day at its peak, in 2015 (Correo del Sur, 2 March 2026). San Alberto, once the giant field of the country, gave only 1.48 million a day in the middle of 2025 (eju.tv, 10 July 2025). "
           "The point is the town of Villa Montes (OpenStreetMap), one of the two municipalities named for its gas plant, not the field itself.",
      coord='approx', _use=[98, 99, 101, 102, 103, (105, 'where the gas plant of the field stands'), (106, 'the present output and the peak of the field'), (107, 'the field of San Alberto: its output, and what it was')])
B.add('bolivia-brazil', 'Bolivia-Brazil gas pipeline (GASBOL)', 'pipeline', ['natural-gas'], [(-62.9017, -18.1931), (-61.7794, -18.4178), (-60.6703, -18.5294), (-59.5239, -18.6381), (-58.4250, -18.8953), (-57.8192, -19.1097), (-57.65075, -19.00060), (-47.05956, -22.90564), (-51.17995, -29.92160)],
      page=111, s='operator-reports', cs=['BOL', 'BRA'], product='gas', length_km=3150, operator='Gas TransBoliviano, GTB, in Bolivia (YPFB Transporte 51%, 2B Ametrino 38%, Petrobras 11%); TBG in Brazil', owner=B.own(109, s='operator-reports', y=2025), opened=1999,
      capacity=fig(12, 'bcm/y', None, 'natural gas, at Mutún, where it is handed over to Brazil (operator, 23 February 2026)', '32.85 million cubic metres a day'),
      output=out(5.43, 'bcm/y', 2024, 'throughput', 'natural gas carried by the Bolivian part, for export and for the home market together; the sum of the twelve monthly means (annual report of the operator for 2024)', '13.11 to 18.78 million cubic metres a day, by month'),
      status='operating', statusAsOf='2026-12', coord='approx',
      note="The way out of Bolivia's gas, 557 km of it in Bolivia. Brazil took 8 million cubic metres a day of Bolivian gas in August 2026, 22% less than a year before (Brazilian agency ANP, October 2026). Since 1 October 2026 the pipeline system of Bolivia also carries Argentine gas to Brazil (Correo del Sur, 7 December 2026). "
           "Drawn in straight lines between the six stations of the Bolivian part (operator) and the towns of Corumbá, Campinas and Canoas (OpenStreetMap), which Wikipedia names on its way.",
      _use=[(109, 'who holds Gas TransBoliviano, and with which shares (the file is a scan without text: see PDF page 20, printed page 18, as an image)'), 111, (112, 'the gas carried in each month of 2024 (the file is a scan without text: see PDF page 19, printed page 37, as an image)'), 115, 116, 117, 118,
            (119, 'the length of the pipeline, and what it links'), (120, 'the Bolivian part: its length, its ends, who runs it'), (122, 'the Bolivian gas that Brazil took in August 2026, and the change'), (126, 'Argentine gas through Bolivia: since when')],
      _src=['https://en.wikipedia.org/wiki/GASBOL', GTB+'izozog/', GTB+'chiquitos/', GTB+'robore/', GTB+'yacuses/'],
      _ask=[(GTB+'izozog/', 'Izozog station of the Bolivia-Brazil pipeline: which coordinates does the page print?', '18°25’4”, 61°46’46”'), (GTB+'chiquitos/', 'Chiquitos station: which coordinates does the page print?', '18°31’46”, 60°40’13”'),
            (GTB+'robore/', 'Roboré station: which coordinates does the page print?', '18°38’17”, 59°31’26”'), (GTB+'yacuses/', 'Yacuses station: which coordinates does the page print?', '18°53’43”, 58°25’30”'),
            ('https://en.wikipedia.org/wiki/GASBOL', 'Bolivia-Brazil pipeline: which places does the page name on its way, and which capacity and length?', 'Rio Grande, Corumbá, Campinas, Guararema, Canoas; 11 bcm/y; 3,150 km')])
SITES = B.sites
