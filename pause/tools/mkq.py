"""mkq.py DRAFT.py ISO3 ...   questions for the second readers from the facts a draft uses.

A draft site holds _use = [n, (n, 'topic'), ...]: the numbers of brief.py for its country; an "other" fact needs a neutral topic.
_qname gives the name used in the questions when the site's own is not enough. EXTRA = {'ISO3': [(name, n or (n, topic)), ...]} adds facts of no site.
Questions of the same site, page and field are asked once. The USGS chapters of 2024, already read twice, are left out.
"""
import json
import os
import runpy
import sys

S = '/tmp/claude-0/s/448338169709/scratchpad'
ASK = {
    'owners': 'who owns it and who operates it according to this page, with which shares, and as of when?',
    'capacity': 'which capacity does the page give (each figure with its unit, what it counts and which part of the site it covers), for which year or date, and is it installed, designed, planned or estimated?',
    'output': 'which {what} does the page give (each figure with its unit, what it counts and the period it covers)?',
    'opened': 'when did it start, according to this page?',
    'status': 'what does the page say about its state (running, stopped, reduced, restarted, under construction), and of which date does it speak?',
    'position': 'which coordinates or which place does the page give for it, and for what exactly?',
    'cargo': 'which cargoes does the page name for it (loaded, unloaded), with figures and years where it gives them?',
}


def main():
    d = runpy.run_path(sys.argv[1])
    af = f'{S}/drafts/answers.json'
    ans = json.load(open(af)) if os.path.exists(af) else {}
    for iso in sys.argv[2:]:
        frozen = f'{S}/drafts/frozen/{iso}.json'          # the copy the draft was written from
        first = json.load(open(frozen if os.path.exists(frozen) else f'{S}/research/first/{iso}.json'))
        facts, n = {}, 0
        for s in first['sites']:
            for f in s['facts']:
                n += 1
                facts[n] = (s, f)
        rows = []
        for s in d['SITES']:
            if s.get('_iso', s['c']) == iso:
                rows += [(s.get('_qname') or s['name'], s['id'], x) for x in s.get('_use', [])]
        rows += [(name, 'extra', x) for name, x in (d.get('EXTRA') or {}).get(iso, [])]
        asks = [(s['id'], *a) for s in d['SITES'] if s.get('_iso', s['c']) == iso for a in s.get('_ask', [])]
        got = {}                                  # (url, question) -> [site, [what I hold]]
        for name, sid, x in rows:
            n, topic = x if isinstance(x, tuple) else (x, None)
            f = facts[n][1]
            if '/myb3-2024-' in (f.get('url') or ''):
                continue
            mine = {k: f[k] for k in ('field', 'value', 'unit', 'what', 'of', 'orig', 'year', 'asOf', 'planned', 'lat', 'lon', 'quote') if f.get(k) is not None}
            if topic:
                q = f'{name}: what does the page say about {topic}?'
            elif f['field'] in ASK:
                q = f"{name}: " + ASK[f['field']].format(what=str(f.get('what') or 'output'))
            else:
                sys.exit(f'{iso} fact {n} ({sid}) is an "other": give a topic')
            got.setdefault((f['url'], q), [sid, []])[1].append(mine)
        for sid, url, q, mine in asks:
            got.setdefault((url, q), [sid, []])[1].append(mine)
        order = []
        for url, _ in got:
            if url not in order:
                order.append(url)
        for k in [k for k in ans if k.rsplit('-', 1)[0] == iso]:
            del ans[k]
        out = []
        for url in order:                         # one page after the other
            for (u, q), (sid, mine) in got.items():
                if u == url:
                    i = f'{iso}-{len(out) + 1}'
                    out.append({'q': i, 'url': u, 'question': q})
                    ans[i] = {'site': sid, 'url': u, 'question': q, 'mine': mine}
        json.dump(out, open(f'{S}/research/questions/{iso}.json', 'w'), ensure_ascii=False, indent=1)
        print(iso, len(out), 'questions on', len({r['url'] for r in out}), 'pages')
    json.dump(ans, open(af, 'w'), ensure_ascii=False, indent=1)


main()
