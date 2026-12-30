"""compare.py DRAFT-ISO3 [--diff]   my answers (drafts/answers.json) and the second reader's, question by question;
the second reader's quote is looked for in the saved text of the page."""
import hashlib, json, os, re, sys
S = '/tmp/claude-0/s/448338169709/scratchpad'
def norm(t): return re.sub(r'[\s\u00ad]+', ' ', t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u2013', '-').replace('\u2014', '-')).strip().lower()
cache = {}
def page(url):
    if url not in cache:
        p = f"{S}/research/pages/{hashlib.sha1(url.encode()).hexdigest()[:16]}/text.txt"
        cache[url] = norm(open(p, errors='replace').read()) if os.path.exists(p) else None
    return cache[url]
def check(q, url):
    t = page(url)
    if t is None: return 'no saved text'
    parts = [norm(x) for x in re.split(r'\.\.\.|…|\|', q) if len(norm(x)) > 3]
    ok = sum(1 for x in parts if x in t)
    return 'ok' if ok == len(parts) else f'{ok}/{len(parts)}'
ans = json.load(open(f'{S}/drafts/answers.json'))
for iso in [a for a in sys.argv[1:] if not a.startswith('--')]:
    f = f'{S}/research/second/{iso}.json'
    if not os.path.exists(f):
        print(iso, 'no second reading yet'); continue
    second = {r['q']: r for r in json.load(open(f))}
    for q, a in ans.items():
        if q.rsplit('-', 1)[0] != iso: continue
        r = second.get(q)
        print(f"\n{q} [{a['site']}] {a['question']}\n   {a['url']}")
        for m in (a['mine'] if isinstance(a['mine'], list) else [a['mine']]): print('   MINE  ', m)
        if not r: print('   SECOND  no answer'); continue
        fig = ' '.join(str(r.get(k)) for k in ('value', 'unit', 'year') if r.get(k) is not None)
        qs = r.get('quote')
        qs = qs if isinstance(qs, list) else [qs] if qs else []
        print(f"   SECOND {r.get('answer')}" + (f"  || {fig} | {r.get('of')}" if fig else ''))
        for x in qs: print(f"          [{check(x, r.get('url') or a['url'])}] \"{x}\"")
        if r.get('remark'): print(f"          remark: {r['remark']}")
