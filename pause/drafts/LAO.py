import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
A = K['Country']('LAO', 'laos')
PBM = 'Phu Bia Mining (PanAust 90%, Government of Laos 10%)'
A.add('nong-bok-potash', 'Nong Bok (Asia-Potash)', 'mine', ['potash'], (104.79883, 17.05083), page=7, s='operator-reports', operator='Asia-Potash International (100%)', owner=dict(y=2025),
      capacity=fig(3, 'Mt/y', 2025, 'potassium chloride, three lines of 1 Mt a year; the third began its trial run on 6 December 2025', '3 million tonnes a year'),
      output=out(2.01, 'Mt/y', 2025, 'production', 'potassium chloride', '2.0115 million tonnes'),
      status='operating', statusAsOf='2026-12', coord='approx',
      note="Potash mine in Khammouane Province. It gave 2.16 Mt from January to September 2026, more than in the whole of 2025 (Securities Times, 23 December 2026). The potash leaves through a berth of the company in the port of Vung Ang, in Viet Nam, since April 2025 (annual report for 2025). "
           "Two sinkholes opened in December 2024, and the work near them was stopped (Radio Free Asia, 2 January 2025). The point is the district of Nong Bok (OpenStreetMap), not the mine itself.",
      _use=[1, 4, 7, 9, (12, 'where the mine lies'), (16, 'the output of the first nine months of 2026'), (18, 'the port and the berth through which the potash leaves'), (20, 'the sinkholes of December 2024, and what the authorities did')])
A.add('thakhek-potash', 'Thakhek (Lao Kaiyuan)', 'mine', ['potash'], (104.80645, 17.39462), page=23, s='operator-reports', operator='Lao Kaiyuan Mining (Qingdao East Steel Tower 100%)', owner=dict(y=2025),
      capacity=fig(1, 'Mt/y', 2025, 'potassium chloride', '1 million tonnes a year'),
      output=out(1.3, 'Mt/y', 2025, 'production', 'potassium chloride', '1.3001 million tonnes'),
      status='operating', statusAsOf='2026-06', coord='approx',
      note="Potash mine and plant in Khammouane Province. Its parent company, which holds the whole of it, plans two more lines of 1 Mt a year each (Huajin Securities, 7 May 2026). " + TOWN,
      _use=[21, 23, 26, 27, 29])
A.add('houaphanh-iron-ore', 'Houaphanh', 'mine', ['iron-ore'], (104.04736, 20.41515), operator='Lao Mining Co. (Gimpex)',
      capacity=cap(3, 'Mt/y', 'iron ore, gross weight', '3,000,000 metric tons', est=True, extra=', 1.9 Mt of iron content'), status='not-stated', coord='approx',
      note="Iron ore mine in Houaphanh Province, in the north-east. Laos mined 3.07 Mt of iron ore in 2024, all its mines together (USGS); no page read here says how much came from this one. The point is the town of Xam Neua (OpenStreetMap), the district that the USGS names, not the mine itself.",
      _use=[75, 76, (78, 'the iron ore that Laos mined in 2023 and 2024')])
A.add('phu-kham', 'Phu Kham', 'mine', ['copper', 'gold', 'silver'], (102.912, 18.8824), operator=PBM,
      capacity=cap(50, 'kt/y', 'copper in concentrate', '50,000 metric tons', est=True),
      output=out(36.4, 'kt/y', 2024, 'production', 'copper in concentrate, all Laos, where the USGS lists no other producer of concentrate', '36,400 metric tons'),
      status='operating', statusAsOf='2026-12',
      note="Copper and gold mine about 140 km north of Vientiane. Most of the copper concentrate goes by road into Viet Nam: 75% of it by the border crossing of Naphao (Vientiane Times, 8 July 2026). PanAust belongs to Guangdong Rising, a company of the Chinese state (Vientiane Times, 5 September 2025). "
           "Coordinates: Wikipedia, Phu Kham mine.",
      _use=[34, 35, 36, 38, 42, 43, (44, 'where the mine lies'), (47, 'the way the copper concentrate leaves the country')])
A.add('ban-houayxai', 'Ban Houayxai', 'mine', ['gold', 'silver'], (103.09248, 18.89769), page=53, s='trade-press', operator=PBM, owner=dict(y=2024, s='usgs-myb', url=K['myb']('laos'), read='2026-12'), opened=2012,
      output=out(2.39, 't/y', 2024, 'production', 'gold; 663,447 ounces of silver besides', '76,827 oz'),
      status='operating', statusAsOf='2026-11', coord='approx',
      note="Open-pit gold and silver mine, about 25 km west of the Phu Kham mine of the same company (PanAust). The point is the district of Anouvong (OpenStreetMap), not the mine itself.",
      _use=[49, 53, 55, 56, 57, (58, 'where the mine lies')])
A.add('sepon', 'Sepon', 'mine', ['gold', 'copper'], (105.94928, 16.97230), page=67, s='trade-press', operator='Lane Xang Minerals (Chifeng Jilong Gold Mining 90%, Government of Laos 10%)', owner=A.own(61, s='operator-reports', y=2025), opened=2003,
      capacity=dict(v=6.02, u='t/y', y=2024, n='gold, estimated annual capacity, basis not stated (USGS Minerals Yearbook 2024)', orig='6.02 metric tons'),
      output=out(6, 't/y', 2025, 'production', 'gold; the page also prints it as 212,000 ounces, which would be 6.6 t; 7,000 t of copper besides', '6 t'),
      status='operating', statusAsOf='2026-10', coord='approx',
      note="Gold and copper mine in Savannakhet Province, with open pits and underground works; a second underground mine opened in July 2026 (International Mining, 31 July 2026). Zijin Mining controls Chifeng since October 2026 (Mining.com.au, 24 October 2026). "
           "The point is the town of Vilabouly (OpenStreetMap), not the mine itself.",
      _use=[61, (62, 'who controls the parent company since October 2026, and with which share'), 64, 66, 67, 68, 69, (71, 'where the mine lies'), (72, 'the second underground mine')])
A.add('houameuang', 'Houameuang', 'mine', ['rare-earths'], (103.84245, 20.06850), operator='Lao-China Northern Rare Earth Development 2', owner=A.own(81, y=2026), opened=2023,
      capacity=cap(7.5, 'kt/y', 'rare earth oxides in concentrate, of the mine in Houameuang district', '7,500 metric tons', est=True),
      status='suspended', statusAsOf='2026-11', statusNote='Suspended by the province in November 2026, after a pond burst in the night of 1 to 2 November (ThaiPublica, 27 December 2026)',
      note="Rare earth mines in the districts of Houameuang and Xam Neua, Houaphanh Province; the pond that burst is in Xam Neua. The owners are Beijing Platinum World Technology Development, of China, and a Lao company; the shares are not stated. "
           "From 2023 to March 2025 the company exported more than 10,300 t of rare earth ores (The Star, 17 March 2025). The point is the district of Houameuang (OpenStreetMap).",
      coord='approx', _use=[81, 82, 83, 84, (87, 'the stoppage of November 2026: by whom, on which day and why'), (86, 'the exports of the company since it began'), (89, 'the places that the project covers, and where the pond burst')])
A.add('dak-cheung', 'Dak Cheung', 'mine', ['bauxite'], (107.30964, 15.38686), page=97, s='trade-press', operator='VPG Lao-Viet (Viet Phuong Investment Group, Viet Nam)', owner=dict(y=2026),
      capacity=dict(v=2.5, u='Mt/y', n='bauxite, plant that is to wash the ore; ore or washed product not stated (VietnamPlus, 24 May 2026)', orig='2.5 million tonnes a year', planned=True),
      status='construction', statusAsOf='2026-09', coord='approx',
      note="Bauxite and alumina complex being built in Sekong Province: washed ore is planned for November 2028 and alumina for November 2030, 1 Mt a year at first (VietnamPlus, 10 September 2026). Raw bauxite of this district already went to China in September 2023, by road and through the port of Chu Lai, in Viet Nam "
           "(Báo Đầu tư, 4 October 2023); no page read here names the mine or its tonnage. The point is the district of Dak Cheung (OpenStreetMap), not the site itself.",
      _use=[93, 94, 96, 97, 98, (99, 'the raw ore that leaves the district: how much, whose, by which way and for where'), (100, 'the trucks of bauxite from Laos'), (103, 'what the complex is to make instead of raw ore')])
SITES = A.sites
