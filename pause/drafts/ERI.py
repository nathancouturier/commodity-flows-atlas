import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
R = K['Country']('ERI', 'eritrea')
R.add('bisha', 'Bisha', 'mine', ['zinc', 'copper', 'silver', 'gold'], (37.50251, 15.51442), page=8, s='operator-reports', operator='Bisha Mining Share Co. (Zijin Mining Group 55%, Eritrean National Mining Corp., ENAMCO, 45%)', owner=R.own(1, y=2026), opened=2011,
      capacity=dict(v=130, u='kt/y', y=2024, n='zinc in concentrate, estimated annual capacity, basis not stated (USGS Minerals Yearbook 2024)', orig='130,000 metric tons'),
      output=out(83.1, 'kt/y', 2025, 'production', 'zinc in concentrate; 23,013 t of copper and 61.3 t of silver besides', '83,077 metric tons'),
      status='suspended', statusAsOf='2026-10', statusNote='Treatment stopped in October 2026: maintenance brought forward because of a shortage of fuel; some customers were told that it could last around four weeks (Shanghai Metals Market, 16 October 2026); no page read here tells of a restart',
      note="Mine of the Gash-Barka region, 150 km west of Asmara, which began with gold and has given copper since 2013 and zinc since 2016 (Mining Technology, 4 April 2024). Its concentrates leave through the port of Massawa. " + OSM,
      _use=[1, 3, 8, 9, 10, 14, 15, 16, (18, 'how long the stoppage was to last'), (20, 'the zinc of the first half of 2026'), (23, 'where the mine lies'), 52])
R.add('asmara-mines', 'Asmara mines (Emba Derho, Debarwa)', 'mine', ['copper', 'zinc', 'gold'], (38.89632, 15.43220), page=33, s='trade-press', operator='Asmara Mining Share Company (Sichuan Road and Bridge 60%, Eritrean National Mining Corp., ENAMCO, 40%)', owner=R.own(32, s='operator-reports', y=2025),
      capacity=fig(4, 'Mt/y', None, 'raw ore treated, at full rate', '4 million tons', planned=True),
      status='operating', statusAsOf='2026-10',
      note="Several deposits near Asmara. The first shipment, of copper ore from Debarwa, left for China in 2024 by the port of Massawa (AidData); the plant had made its first concentrate by April 2026 (Seetao, 8 April 2026). The point is Emba Derho, the deposit near the plant (OpenStreetMap).",
      _use=[32, 33, 37, 38, 39, (40, 'the first concentrate'), (41, 'the way the ore of Debarwa leaves the country')])
R.add('koka', 'Koka (Zara)', 'mine', ['gold'], (37.96482, 16.50334), operator='Zara Mining Share Co. (SFECO, of Shanghai, 60%, Eritrean National Mining Corp., ENAMCO, 40%)',
      capacity=cap(3, 't/y', 'gold', '3 metric tons'),
      status='operating', statusAsOf='2025-03',
      note="Gold mine in the Anseba region, at work since the end of 2015 (ENAMCO, 25 March 2025) or 2016 (Germany Trade & Invest). The buyers of its gold have mostly been companies of the Middle East (ENAMCO). " + OSM,
      _use=[24, 25, 26, 27, 28, (30, 'who has bought the gold of the mine')])
R.port('massawa', 'Massawa', ['zinc', 'copper'], 'port751',
       "The port of the country's mines: mining products are by far its main cargo, with 30,000 t a month of copper and zinc ores or concentrates from the Bisha mine in May 2024 (Germany Trade & Invest, 31 May 2024). The first copper ore of the Asmara mines left by it too.",
       'ERMSW', 'c66c96c9a1ee40e8b948ecfca64d21db', (39.46164, 15.59948), status='operating', statusAsOf='2026-12', _use=[52, 53, 54, (57, 'the main cargo of the port'), (41, 'the way the ore of Debarwa leaves the country')])
SITES = R.sites
