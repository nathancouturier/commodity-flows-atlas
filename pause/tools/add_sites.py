"""add_sites.py DRAFT.py [--repo DIR] [--dry]

Append the sites of a draft (a Python file with SITES = [dict(...), ...]) to the eight GeoJSON files of
data/infrastructure, in each file's own format (byte for byte the same for what is already there).
A draft site is the feature's properties in order, plus:
  xy     (lon, lat) for a point, or a list of (lon, lat) for a pipeline
  _why, _checks and any other key that begins with "_": working notes, never written.
Refuses a duplicate type:id, a key it does not know, a long dash, and a file whose format it cannot reproduce.
"""
import json
import os
import re
import runpy
import sys

FILES = {'mine': 'mines', 'smelter': 'smelters', 'port': 'ports', 'field': 'fields', 'refinery': 'refineries',
         'lng-export': 'lng', 'lng-import': 'lng', 'pipeline': 'pipelines', 'storage': 'storage'}
ORDER = ['id', 'name', 'type', 'k', 'c', 'cs', 'locode', 'portwatch', 'portwatchNote', 'operator', 'owner', 'opened', 'product', 'length_km',
         'capacity', 'output', 'status', 'statusAsOf', 'statusNote', 'note', 'coord', 's', 'url', 'read']


def dump(doc, one_line):
    return json.dumps(doc, ensure_ascii=False) if one_line else json.dumps(doc, ensure_ascii=False, indent=1)


def main():
    draft = sys.argv[1]
    repo = sys.argv[sys.argv.index('--repo') + 1] if '--repo' in sys.argv else '/home/user/commodity-flows-atlas'
    sites = runpy.run_path(draft)['SITES']
    docs = {}
    for name in sorted(set(FILES.values())):
        path = os.path.join(repo, 'data', 'infrastructure', name + '.geojson')
        text = open(path, encoding='utf-8').read()
        doc = json.loads(text)
        one = '\n' not in text
        if dump(doc, one) != text:
            sys.exit(f'{name}: the format cannot be reproduced')
        docs[name] = (path, doc, one)
    seen = {f"{f['properties']['type']}:{f['properties']['id']}" for _, d, _ in docs.values() for f in d['features']}
    n = {}
    for s in sites:
        key = f"{s['type']}:{s['id']}"
        if key in seen:
            sys.exit(f'{key}: already in the layer')
        seen.add(key)
        bad = [k for k in s if k not in ORDER and k != 'xy' and not k.startswith('_')]
        if bad:
            sys.exit(f'{key}: unknown keys {bad}')
        p = {k: s[k] for k in ORDER if k in s and s[k] is not None}
        txt = json.dumps(p, ensure_ascii=False)
        if re.search('[\u2013\u2014]', txt):
            sys.exit(f'{key}: a long dash in the text')
        xy = s['xy']
        if s['type'] == 'pipeline':
            geom = {'type': 'LineString', 'coordinates': [[round(a, 5), round(b, 5)] for a, b in xy]}
        else:
            geom = {'type': 'Point', 'coordinates': [round(xy[0], 5), round(xy[1], 5)]}
        docs[FILES[s['type']]][1]['features'].append({'type': 'Feature', 'properties': p, 'geometry': geom})
        n[s['type']] = n.get(s['type'], 0) + 1
    if '--dry' not in sys.argv:
        for path, doc, one in docs.values():
            text = dump(doc, one)
            if text != open(path, encoding='utf-8').read():
                open(path, 'w', encoding='utf-8').write(text)
    print(len(sites), 'sites', n, '(dry run)' if '--dry' in sys.argv else 'written')


main()
