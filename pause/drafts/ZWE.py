import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
Z = K['Country']('ZWE', 'zimbabwe')
Z.add('arcadia', 'Arcadia', 'mine', ['lithium'], (31.42434, -17.77149), operator='Prospect Lithium Zimbabwe (Zhejiang Huayou Cobalt 100%)', owner=Z.own(1, s='operator-reports', y=2025, since='2025-12'), opened=2023,
      capacity=fig(0.45, 'Mt/y', 2024, 'lithium concentrates, design capacity: 250,000 t of spodumene and 200,000 t of petalite', 'about 450,000 metric tons'),
      status='operating', statusAsOf='2026-10',
      note="Open-pit lithium mine about 30 km east of Harare (Bulawayo24, 26 April 2026). Beside selling concentrate, its owner turns some of it into lithium sulphate in Zimbabwe, and has exported it since April 2026 (Reuters, 25 August 2026). "
           "Zimbabwe means to stop exports of lithium concentrate from January 2027, but may put the ban off (Shanghai Metals Market, 24 December 2026). " + OSM,
      _use=[1, 3, 6, 7, (9, 'where the mine lies'), (10, 'the plant that makes lithium sulphate, and its exports'), (14, 'the ban on exports of lithium concentrate')])
Z.add('bikita', 'Bikita', 'mine', ['lithium'], (31.42703, -19.96387), page=17, s='trade-press', operator='Bikita Minerals (Sinomine Resource Group 100%)', owner=Z.own(16, y=2026),
      capacity=fig(0.6, 'Mt/y', 2026, 'spodumene and petalite concentrate together, two plants', '600,000 tons'),
      status='operating', statusAsOf='2026-08',
      note="Lithium mine that has worked for more than 70 years (Mining Zimbabwe, 14 April 2026), bought by Sinomine in 2022 (FurtherAfrica, 15 October 2026). Exports of its concentrate stopped from February 2026, when Zimbabwe suspended them, and started again in May (Xinhua, 15 May 2026). "
           "A lithium sulphate plant is being built there, for mid-2027. " + OSM,
      _use=[16, 17, 22, (21, 'the plant under construction at the mine'), (25, 'the stoppage of exports in 2026 and the restart'), (26, 'how long the mine has worked'), (27, 'when the present owner bought the mine')])
Z.add('zimasco-kwekwe', 'Kwekwe (ZIMASCO)', 'smelter', ['ferro-alloys'], (29.81400, -18.92844), operator='ZIMASCO (Sinosteel, majority)', owner=Z.own(28, s='operator-reports'), opened=1962,
      capacity=cap(180, 'kt/y', 'ferro-chromium', '180,000 metric tons'),
      status='operating', statusAsOf='2026-07', statusNote='Two of its eight furnaces running in May 2026, because of the price of electricity (OPIS, 4 May 2026)',
      note="Ferro-chromium smelter. Its product goes by rail to the port of Maputo in Mozambique (ZIMASCO, read in December 2026). The High Court put the company under corporate rescue in March 2025, over its debts (Bulawayo24, 17 March 2025). " + TOWN,
      coord='approx', _use=[28, 30, 32, 33, (35, 'how many furnaces were running, and why'), (36, 'how the ferro-chromium leaves the country'), (39, 'the decision of the High Court on the company')])
Z.add('afrochine-selous', 'Selous (Afrochine)', 'smelter', ['ferro-alloys'], (30.38003, -18.05691), operator='Afrochine Smelting (Tsingshan group)',
      capacity=cap(180, 'kt/y', 'ferro-chromium', '180,000 metric tons'),
      status='operating', statusAsOf='2026-07',
      note="Ferro-chromium smelter that supplies the stainless-steel works of the Tsingshan group (USGS Minerals Yearbook 2024). A solar plant of 115 MW, meant to feed it, is to start in July 2027 (Shanghai Metals Market, 15 October 2026). " + OSM,
      _use=[42, (45, 'the solar plant that is to feed the smelter')])
Z.add('african-chrome-fields', 'African Chrome Fields (Lalapanzi)', 'mine', ['chromium'], (30.183, -19.333), operator='African Chrome Fields (Moti Group)',
      output=out(0.36, 'Mt/y', 2024, 'production', 'chromium ore concentrate, all the workings of the company, about', 'about 360,000 metric tons'),
      status='not-stated',
      note="Chromium ore dug from river deposits along the Great Dyke, washed at seven plants at Lalapanzi, Ngezi and Chinyika Ranch (African Chrome Fields, read in December 2026). The chromium ore mined in Zimbabwe fell by 61.7% in the first quarter of 2026 "
           "(Shanghai Metals Market, 26 August 2026). The point is Lalapanzi, one of the three areas (Wikipedia).",
      coord='approx', _use=[(53, 'the washing plants: how many, where'), (58, 'the chromium ore output of the country in the first quarter of 2026')])
Z.add('zimplats', 'Ngezi and Selous (Zimplats)', 'mine', ['pgm', 'nickel', 'copper'], (30.35719, -18.66672), page=64, s='operator-reports', operator='Zimplats (Impala Platinum 87%)', owner=dict(y=2026), opened=2001,
      capacity=fig(7.9, 'Mt/y', None, 'ore milled, all the concentrators together (site visit slides of November 2026)', '7.9 million tonnes'),
      output=out(18.9, 't/y', 2026, 'production', 'platinum, palladium, rhodium, ruthenium, iridium and gold together, in final product, in the year to June 2026; 5,782 t of nickel in matte besides (Impala Platinum, 2 September 2026)', '606,294 ounces'),
      status='operating', statusAsOf='2026-09',
      note="Four underground mines at Ngezi, whose ore is concentrated there and at Selous, 77 km to the north, where the smelter stands. The matte and the concentrate go to one customer, Impala Platinum. The point is the Ngezi mine (OpenStreetMap).",
      _use=[60, 62, 64, 65, 66, 67, (69, 'where the smelter stands, and how far from the mines'), (70, 'the mines, the concentrators and the smelter'), (72, 'who buys the products')])
Z.add('hwange', 'Hwange', 'mine', ['thermal-coal', 'met-coal'], (26.50344, -18.35110), page=85, s='trade-press', operator='Hwange Colliery Company (state-owned)', owner=Z.own(84, y=2026),
      capacity=fig(15, 'Mt/y', 2026, 'coal, all grades, "up to", as the company said in June 2026; basis not stated', 'up to 15 million tonnes'),
      output=out(7, 'Mt/y', 2025, 'production', 'coal, yearly rate named in August 2025, "over"; not the total of a closed year (Bulawayo24, 7 August 2025)', 'over seven million metric tonnes'),
      status='operating', statusAsOf='2026-07',
      note="Coal mine of a company founded in 1899 (Wikipedia, Hwange Colliery). Its coke ovens, idle since 2014, were started again in 2026 (Mining Index, 27 July 2026); another coke plant in Hwange, of Zhong Jin He Li Energy, makes about 250,000 t a year (Bulawayo24, 12 May 2026). "
           "The point is the office of the colliery (OpenStreetMap).",
      _use=[84, 85, 86, 87, (89, 'when the company was founded'), (90, 'the coke ovens: how long they stood idle'), (93, 'another coke plant in Hwange: whose, and how much it makes')])
Z.add('blanket', 'Blanket', 'mine', ['gold'], (28.90955, -20.86071), page=99, s='operator-reports', operator='Blanket Mine (Caledonia Mining 64%, Zimbabwean shareholders 36%)', owner=Z.own(96, s='operator-reports', y=2026), opened=1904,
      capacity=dict(v=2, u='t/y', y=2024, n='gold, estimated annual capacity, basis not stated (USGS Minerals Yearbook 2024)', orig='2 metric tons'),
      output=out(2.37, 't/y', 2025, 'production', 'gold', '76,213 ounces'),
      status='operating', statusAsOf='2026-11',
      note="Underground gold mine, about 15 km north-west of Gwanda (Wikipedia, Blanket Mine). Caledonia expects 69,000 to 72,500 ounces in 2026, about 2.2 t, because compressed air was short from July to September (Caledonia Mining, 12 November 2026). " + OSM,
      _use=[96, 99, 101, 102, (104, 'where the mine lies'), (105, 'the output expected in 2026, and why')])
SITES = Z.sites
