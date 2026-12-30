"""show.py ISO3 [--bad]   print the facts of a first reading, each with a check of its quote against the saved text of its page.

Mark in front of a fact:  ok  the quote is on the page | ~  most of its words are there, in order | NO  not found | ??  the page was not saved by the helper
"""
import hashlib
import json
import os
import re
import sys
import unicodedata

S = '/tmp/claude-0/s/448338169709/scratchpad'
USGS = 'https://pubs.usgs.gov/myb/vol3/2024/myb3-2024-'


def norm(t):
    t = unicodedata.normalize('NFKD', t)
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u2013', '-').replace('\u2014', '-').replace('\u00ad', '')
    return re.sub(r'[^a-z0-9.,%$]+', ' ', t).strip()


_cache = {}


def page(url):
    if url in _cache:
        return _cache[url]
    f = None
    base = url.split('#')[0]
    if base.startswith(USGS):
        f = f"{S}/usgs/{base[len(USGS):-4]}.txt"
    if not f or not os.path.exists(f):
        for u in (url, base):
            g = f"{S}/research/pages/{hashlib.sha1(u.encode()).hexdigest()[:16]}/text.txt"
            if os.path.exists(g):
                f = g
                break
    _cache[url] = norm(open(f, errors='replace').read()) if f and os.path.exists(f) else None
    return _cache[url]


def check(quote, url):
    t = page(url)
    if t is None:
        return '??'
    parts = [norm(p) for p in re.split(r'\.\.\.|\u2026|\[\.\.\.\]|\s\|\s|\s/\s|\n', quote or '')]
    parts = [p for p in parts if len(p) > 2]
    if not parts:
        return 'NO'
    if all(p in t for p in parts):
        return 'ok'
    words = [w for p in parts for w in p.split()]
    # words in order, each within 400 characters of the one before (a table cell broken over lines)
    best = 0
    for start in [m.start() for m in re.finditer(re.escape(words[0]), t)][:300]:
        pos, hit = start, 0
        for w in words:
            k = t.find(w, pos, pos + 400)
            if k >= 0:
                hit += 1
                pos = k + len(w)
        best = max(best, hit)
    return '~ ' if best >= 0.8 * len(words) else f'NO({best}/{len(words)})'


def main():
    iso = sys.argv[1]
    bad = '--bad' in sys.argv
    d = json.load(open(f'{S}/research/first/{iso}.json'))
    n = {}
    for s in d['sites']:
        if not bad:
            print(f"\n=== {s['id']} | {s['name']} | {s['type']} | {', '.join(s['commodities'])}\n    why: {s.get('why')}")
        for f in s['facts']:
            m = check(f.get('quote'), f.get('url', ''))
            n[m.split('(')[0].strip()] = n.get(m.split('(')[0].strip(), 0) + 1
            if bad and m in ('ok', '~ '):
                continue
            v = f.get('value')
            if f['field'] == 'position':
                v = f"{f.get('lat')}, {f.get('lon')}"
            extra = ' '.join(str(x) for x in (f.get('unit'), f.get('what'), ('PLANNED' if f.get('planned') else None), f"y={f.get('year')}" if 'year' in f else None,
                                              f"asOf={f.get('asOf')}" if f.get('asOf') else None) if x)
            print(f"  [{m}] {(s['id'] + ' ') if bad else ''}{f['field']}: {v} {extra} | of: {f.get('of')} | orig: {f.get('orig')}\n        \"{f.get('quote')}\"\n        {f.get('publisher')} {f.get('pageDate')} {f.get('url')}")
        if s.get('conflicts') and not bad:
            for c in s['conflicts']:
                print('  CONFLICT:', c)
    if not bad:
        for x in d.get('leftOut', []):
            print('  left out:', x.get('site'), '|', x.get('why'))
    print('\nquotes:', n)


main()
