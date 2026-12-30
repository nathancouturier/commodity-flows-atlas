"""brief.py ISO3 [--q 3,7,12] [--urls]   the facts of a first reading, one short line each, numbered over the whole file; the flag says whether the
quote stands on the saved page. --q prints the quotes of the numbers given."""
import json
import signal
import sys

signal.signal(signal.SIGPIPE, signal.SIG_DFL)

S = '/tmp/claude-0/s/448338169709/scratchpad'
ns = {}
exec(compile(open(f'{S}/tools/show.py').read().rsplit('main()', 1)[0], 'show', 'exec'), ns)
iso = sys.argv[1]
import os
frozen = f'{S}/drafts/frozen/{iso}.json'
d = json.load(open(frozen if '--frozen' in sys.argv and os.path.exists(frozen) else f'{S}/research/first/{iso}.json'))
want = set()
if '--q' in sys.argv:
    want = {int(x) for x in sys.argv[sys.argv.index('--q') + 1].split(',')}
urls, n = {}, 0


def u(f):
    k = f.get('url')
    if k not in urls:
        urls[k] = (len(urls) + 1, f.get('publisher'), f.get('pageDate'))
    return urls[k][0]


for s in d['sites']:
    if not want:
        print(f"\n=== {s['id']} | {s['name']} | {s['type']} | {', '.join(s.get('commodities') or [])}")
    for f in s['facts']:
        n += 1
        k = u(f)
        if want:
            if n in want:
                print(f"{n} [{ns['check'](f.get('quote'), f.get('url'))}] {f['field']}: {f.get('value')} {f.get('unit') or ''} {f.get('year') or f.get('asOf') or ''}\n    \"{f.get('quote')}\"\n    {f.get('url')}  {f.get('publisher')} {f.get('pageDate')}")
            continue
        mark = ns['check'](f.get('quote'), f.get('url')).strip()
        v = f.get('value')
        if f['field'] == 'position':
            v = next((f"{f[a]}, {f[b]}" for a, b in (('lat', 'lon'), ('latitude', 'longitude')) if f.get(a) is not None), v)
        v = ', '.join(v) if isinstance(v, list) and all(isinstance(x, str) for x in v) else v
        bits = [str(v), f.get('unit') or '', f.get('what') or '', 'PLANNED' if f.get('planned') else '', ('y' + str(f['year'])) if f.get('year') else '', ('asOf ' + str(f['asOf'])) if f.get('asOf') else '',
                ('{' + str(f['of']) + '}') if f.get('of') else '', ('<' + str(f['orig']) + '>') if f.get('orig') else '']
        print(f"{n}{'' if mark == 'ok' else ' [' + mark + ']'} {f['field']}: {' '.join(b for b in bits if b)} u{k}")
    if not want:
        for c in s.get('conflicts') or []:
            print('   CONFLICT', c if isinstance(c, str) else json.dumps(c, ensure_ascii=False))
if not want:
    for c in d.get('conflicts') or []:
        print('CONFLICT', c if isinstance(c, str) else json.dumps(c, ensure_ascii=False))
    for x in d.get('leftOut') or []:
        print('left out:', x if isinstance(x, str) else ' | '.join(str(v) for v in x.values()))
    print('\nPAGES')
    for k, (i, p, dt) in urls.items():
        print(f'u{i} {p} {dt} {k}')
