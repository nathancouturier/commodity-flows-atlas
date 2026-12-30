import runpy
K = runpy.run_path('/tmp/claude-0/s/448338169709/scratchpad/drafts/kit.py')
OSM, TOWN, cap, fig, out = K['OSM'], K['TOWN'], K['cap'], K['fig'], K['out']
N = K['Country']('NCL', 'new-caledonia')
SLN = 'Société Le Nickel, SLN (Eramet 66%)'
NMC = 'Nickel Mining Company, NMC (SMSP 51%, POSCO 49%)'
sln = N.own(1, s='operator-reports', y=2026)
nmc = {'y': 2024, 'read': '2026-12', 's': 'usgs-myb', 'url': N.url(4)}
N.add('doniambo', 'Doniambo', 'smelter', ['nickel'], (166.43955, -22.25441), page=5, s='operator-reports', operator=SLN, owner=sln, opened=1910,
      capacity=fig(60, 'kt/y', None, 'nickel in ferronickel, about, nominal capacity (Les Nouvelles Calédoniennes, 21 April 2026; the USGS estimates the same); Eramet, in its report for 2025, calls 3,000 t a month about 75% of the nominal rate', '60,000 metric tons'),
      output=out(36.3, 'kt/y', 2025, 'production', 'nickel in ferronickel', '36.3 thousand metric tons'),
      status='operating', statusAsOf='2026-12',
      note="Ferronickel smelter at Nouméa, the only one of the territory at work in 2025. Its ore comes by ship from SLN's own mines, such as Népoui-Kopéto and Tiébaghi, and since November 2026 also from Koniambo. "
           "The sale of SLN to the Indian group Jindal was under negotiation in December 2026 (Les Nouvelles Calédoniennes, 18 December 2026). " + OSM,
      _use=[1, 3, 5, 8, 9, 10, (6, 'which plants made ferronickel in 2025 and in 2024, and what became of the Koniambo plant'), (13, 'the sale of the company: to whom, and has anything been signed'),
            (57, 'where the ore of Népoui goes, and how')],
      _src=[4, 93, 47, 26])
N.add('koniambo', 'Koniambo (Vavouto)', 'smelter', ['nickel'], (164.70324, -21.00756), operator='Koniambo Nickel, KNS (Société Minière du Sud Pacifique, SMSP 100%)', owner=N.own(15, y=2026, since='2026-12'), opened=2013,
      capacity=dict(v=50, u='kt/y', y=2024, n='nickel in ferronickel, estimated annual capacity, basis not stated; Reuters gives 55,000 t (Kitco, 16 December 2026)', orig='50,000 metric tons'),
      output=out(5, 'kt/y', 2024, 'production', 'nickel in ferronickel, about; the furnaces stopped that year', '5,000 metric tons'),
      status='idle', statusAsOf='2026-12',
      note="Ferronickel smelter on the coast at Vavouto, stopped since 2024. SMSP bought Glencore's 49% in December 2026 and wants to open the mine again first; no early restart of the furnaces is planned "
           "(Outremers360 and Nouvelle-Calédonie la 1ère, 11 December 2026). Ore mined before the stop has gone to the Doniambo smelter by ship since November 2026 (Outremers360, 24 November 2026). "
           "Opening year: IEOM, annual report for 2025. " + OSM,
      _use=[15, 21, 22, (25, 'what will start again first, and when'), (26, 'the ore mined before the stop: where it goes, since when, how much is left'), (27, 'the restart of the furnaces')])
N.add('goro-plant', 'Goro (Prony Resources)', 'smelter', ['nickel', 'cobalt'], (166.91247, -22.33616), page=33, s='public-agencies',
      operator='Prony Resources New Caledonia (74% held in trust under the control of the French State)', owner=N.own(28, y=2026, since='2024-02'), opened=2010,
      capacity=fig(40, 'kt/y', 2024, 'nickel in mixed hydroxide, annual capacity, basis not stated; and 4,500 t of cobalt, estimated (USGS Minerals Yearbook 2024)', '40,000 metric tons'),
      output=out(36.031, 'kt/y', 2025, 'production', 'nickel in nickel hydroxide cake', '36,031 metric tons'),
      status='operating', statusAsOf='2026-12',
      note="Mine and hydrometallurgical plant in the south of the main island, with a port of its own. An agreement in principle for its sale to the consortium New Battery Metals was announced on 12 December 2026; "
           "the terms are to be settled by the end of January 2027 (Les Nouvelles Calédoniennes). Opening year: Wikipedia, Goro mine. " + OSM,
      _use=[28, 33, 36, 37, (40, 'the sale of the plant: to whom, what has been agreed, what remains to be settled')], _src=[4, 90])
N.add('tiebaghi', 'Tiébaghi', 'mine', ['nickel'], (164.21071, -20.46200), page=45, s='trade-press', operator=SLN, owner=sln, opened=1997,
      status='operating', statusAsOf='2026-09',
      note="Nickel mine near Koumac, on the west coast, with a conveyor of 1.8 km that runs mostly over the sea (SLN, August 2024). "
           "Its ore washing plant was to stop at the end of December 2026; the mine goes on, and the ore washed until then, about 300,000 t a year, was to go to the Doniambo smelter (Nouvelle-Calédonie la 1ère). " + OSM,
      _use=[44, 45, (47, 'the ore washing plant: when it opened, when and why it stops, and what happens to the ore'), (48, 'how ships are loaded'), (49, 'where the mine lies')])
N.add('nakety', 'Nakéty', 'mine', ['nickel'], (166.04453, -21.54812), page=73, s='trade-press', operator='Nickel Mining Company, NMC; the Ballande group; Pokwetaa', owner=dict(y=2026),
      status='operating', statusAsOf='2026-10',
      note="Several nickel mines round the bay of Nakéty, on the east coast, whose ore is exported. They were blocked for nineteen months, beginning before the unrest of May 2024; "
           "33,000 t of ore held on the shore since April 2024 was loaded for Japan in September 2025 (Nouvelle-Calédonie la 1ère, 17 September 2025). " + TOWN,
      _use=[71, 73, (75, 'the blockade of the mines: from when, for how long'), (77, 'what is done with the ore'), (78, 'the first ship after the blockade: tonnage, destination, origin of the ore')], _src=[80], coord='approx')
N.add('ouaco', 'Ouaco', 'mine', ['nickel'], (164.46952, -20.83629), page=80, s='trade-press', operator=NMC, owner=nmc,
      status='operating', statusAsOf='2025-12',
      note="One of the four mining centres of NMC (Ouaco, Poya, Nakéty and Kouaoua), which feed the smelter of Gwangyang in South Korea: at most 2.7 Mt of ore from the four together in 2025. The centre lies in the commune of Kaala-Gomen, where staff and contractors blocked the company's site on 12 January 2026, fearing that it would run out of money; in April the company was still shipping ore to Korea (Nouvelle-Calédonie la 1ère, 12 January and 9 April 2026). " + TOWN,
      _use=[(80, 'the mining centres of the company and where their ore goes'), (84, 'the ore mined in 2025 by the company: how much, from which sites')], _src=[4, 'https://www.lnc.nc/article/nord/la-troisieme-vie-du-centre-minier-de-ouaco', 'https://la1ere.franceinfo.fr/nouvellecaledonie/salaries-et-sous-traitants-de-la-nmc-a-nouveau-mobilises-a-kaala-gomen-et-poya-1660574.html', 'https://la1ere.franceinfo.fr/nouvellecaledonie/daniel-marini-prendra-la-presidence-de-la-nickel-mining-company-mi-avril-1689995.html'], coord='approx')
N.port('kouaoua', 'Kouaoua', ['nickel'], 'port94',
       "Loading place of SLN's nickel mine of Kouaoua, on the east coast. The mine, blocked from 30 March 2026, was to start again little by little from 1 June (Les Nouvelles Calédoniennes, 28 May 2026). "
       "In June 2026 its conveyor to the coast had been out of service for more than two years; trucks on a road of their own are to replace it (SLN, 12 June 2026).",
       'NCKOU', '610fe4d96faa4479b7d39f3d72bba74a', (165.833, -21.40032), engine=True, status='not-stated',
       _use=[(65, 'the sites that explain the ore output of the third quarter of 2026'), (67, 'the stoppage of 2026: from when to when, and why'), (68, 'the conveyor to the coast and what replaces it'), (69, 'where the mine lies and where the ships are loaded')], _src=[61, 90])
N.port('noumea', 'Nouméa', ['nickel', 'refined-products'], 'port832',
       "Main port of the territory: 3.6 Mt of all cargoes in 2024, of which 2.2 Mt of nickel ore brought from the mines to the Doniambo smelter; ferronickel leaves in containers "
       "(Outremers360, 11 April 2026) and fuels come in (Les Nouvelles Calédoniennes, 14 April 2026). The ore for export is loaded at quays beside the mines.",
       'NCNOU', '59755013b8c54d81b68ee534d285168e', (166.42756, -22.25281), status='operating', statusAsOf='2025',
       _use=[89, 92, 93, 96, (98, 'how ferronickel leaves and how much'), (99, 'where the nickel ore for export is loaded, and how much')])
SITES = N.sites
