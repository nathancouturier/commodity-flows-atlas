"""sheets.py DRAFT.py [ISO3 ...]   one sheet per country, research/sheets/<ISO3>.md: every statement of every site as it would be
published, with the pages that should bear it (the site's url, the owner's url and the pages of _src). For the last check, word for word."""
import os
import re
import runpy
import sys

S = '/tmp/claude-0/s/448338169709/scratchpad'
d = runpy.run_path(sys.argv[1])
only = set(sys.argv[2:])
os.makedirs(f'{S}/research/sheets', exist_ok=True)
by = {}
for s in d['SITES']:
    by.setdefault(s['c'], []).append(s)
for iso, sites in by.items():
    if only and iso not in only:
        continue
    o = [f'# {iso}: {len(sites)} sites', '']
    n = 0
    for s in sites:
        o.append(f"## {s['type']}: {s['name']}  (id {s['id']})")
        lines = [('commodities, the main one first', ', '.join(s['k']))]
        if s.get('cs'):
            lines.append(('countries crossed', ', '.join(s['cs'])))
        if s.get('locode'):
            lines.append(('code', s['locode'] + (' and PortWatch ' + s['portwatch'] if s.get('portwatch') else '')))
        if s.get('operator'):
            w = s.get('owner') or {}
            lines.append(('operator and owners', f"{s['operator']}  [year of the statement: {w.get('y', 'none, page read ' + str(w.get('read')))}{'; since ' + w['since'] if w.get('since') else ''}{'; to check: ' + w['check'] if w.get('check') else ''}]  page: {w.get('url', s['url'])}"))
        for f in ('capacity', 'output'):
            if s.get(f):
                v = s[f]
                lines.append((f, f"{v['v']} {v['u']}, year {v.get('y', 'not stated')}{', ' + v['what'] if v.get('what') else ''}{', PLANNED' if v.get('planned') else ''}: {v.get('n', '')}{'; the page prints: ' + v['orig'] if v.get('orig') else ''}"))
        for f in ('opened', 'product', 'length_km'):
            if s.get(f):
                lines.append((f, str(s[f])))
        lines.append(('status', f"{s['status']}{', as of ' + s['statusAsOf'] if s.get('statusAsOf') else ''}"))
        if s.get('statusNote'):
            lines.append(('status note', s['statusNote']))
        for t in re.split(r'(?<=[.;])\s+(?=[A-ZÉÀ0-9])', s.get('note') or ''):
            if t:
                lines.append(('note', t))
        xy = s['xy']
        lines.append(('point', (f"{xy[1]}, {xy[0]} (lat, lon), " if s['type'] != 'pipeline' else 'line drawn by hand, ') + ('the site itself' if s['coord'] == 'site' else 'approximate')))
        for a, b in lines:
            n += 1
            o.append(f"{n}. **{a}**: {b}")
        pages = []
        for u in [s['url'], (s.get('owner') or {}).get('url')] + list(s.get('_pages') or []):
            if u and u not in pages:
                pages.append(u)
        o.append('Pages:'); o += [f'- {u}' for u in pages]; o.append('')
    open(f'{S}/research/sheets/{iso}.md', 'w').write('\n'.join(o))
    print(iso, len(sites), 'sites', n, 'statements')
