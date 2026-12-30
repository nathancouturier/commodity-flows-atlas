"""questions.py DRAFT.py [ISO3 ...]   write research/questions/<ISO3>.json for the second readers: number, page and neutral question only, never my answer.

In a draft each site has _q = [(url, question, my answer), ...]; the draft may also hold EXTRA = {'ISO3': [(url, question, my answer), ...]}.
Numbers are ISO3-1, ISO3-2 ... in the order of the draft; the pairs with my answers go to drafts/answers.json, which the second readers do not open.
"""
import json
import os
import runpy
import sys

S = '/tmp/claude-0/s/448338169709/scratchpad'


def main():
    d = runpy.run_path(sys.argv[1])
    want = set(sys.argv[2:])
    by = {}
    for s in d['SITES']:
        for u, q, a in s.get('_q', []):
            by.setdefault(s.get('_iso', s['c']), []).append((s['id'], u, q, a))
    for iso, rows in d.get('EXTRA', {}).items():
        for u, q, a in rows:
            by.setdefault(iso, []).append(('extra', u, q, a))
    af = f'{S}/drafts/answers.json'
    ans = json.load(open(af)) if os.path.exists(af) else {}
    for iso, rows in by.items():
        if want and iso not in want:
            continue
        out = []
        for i, (sid, u, q, a) in enumerate(rows, 1):
            out.append({'q': f'{iso}-{i}', 'url': u, 'question': q})
            ans[f'{iso}-{i}'] = {'site': sid, 'url': u, 'question': q, 'mine': a}
        json.dump(out, open(f'{S}/research/questions/{iso}.json', 'w'), ensure_ascii=False, indent=1)
        print(iso, len(out), 'questions on', len({r['url'] for r in out}), 'pages')
    json.dump(ans, open(af, 'w'), ensure_ascii=False, indent=1)


main()
