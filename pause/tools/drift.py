"""drift.py DRAFT.py ISO3   what the first reader changed since the draft was written: the facts the draft uses that are no longer there as they were,
the facts that are new on the same sites, and the conflicts that are new."""
import json, runpy, sys
S = '/tmp/claude-0/s/448338169709/scratchpad'
iso = sys.argv[2]
old, new = json.load(open(f'{S}/drafts/frozen/{iso}.json')), json.load(open(f'{S}/research/first/{iso}.json'))
def rows(d):
    n = 0
    for s in d['sites']:
        for f in s['facts']:
            n += 1
            yield n, s, f
KEY = lambda f: json.dumps({k: f.get(k) for k in ('field', 'value', 'unit', 'year', 'asOf', 'url', 'lat', 'lon')}, sort_keys=True, ensure_ascii=False)
newkeys = {KEY(f) for _, _, f in rows(new)}
oldkeys = {KEY(f) for _, _, f in rows(old)}
used = set()
for s in runpy.run_path(sys.argv[1])['SITES']:
    if s['c'] == iso:
        used |= {x[0] if isinstance(x, tuple) else x for x in s.get('_use', []) if not isinstance(x, str)}
same = old == new
print(iso, 'unchanged' if same else 'CHANGED since the draft')
for n, s, f in rows(old):
    if n in used and KEY(f) not in newkeys:
        print('  used but gone or changed:', n, s.get('id'), f['field'], str(f.get('value'))[:160], '|', (f.get('quote') or '')[:120], '|', f.get('url'))
for n, s, f in rows(new):
    if KEY(f) not in oldkeys:
        print('  new:', n, s.get('id'), f['field'], str(f.get('value'))[:200], f.get('unit') or '', f.get('year') or f.get('asOf') or '', '|', f.get('url'))
c = lambda d: {x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for s in d['sites'] for x in s.get('conflicts', [])}
for x in c(new) - c(old):
    print('  new conflict:', x[:330])
