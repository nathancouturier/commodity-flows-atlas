"""wd.py "name" ["name" ...]   positions held by Wikidata (CC0): label, description, coordinates (P625) of the first matches. One request a second, a
generic client name; stops at the first refusal."""
import sys
import time
import requests

API = 'https://www.wikidata.org/w/api.php'
H = {'User-Agent': 'atlas-geocode-check/1.0', 'Accept-Encoding': 'gzip'}


def ask(**p):
    time.sleep(1.2)
    r = requests.get(API, params={'format': 'json', **p}, headers=H, timeout=30)
    if r.status_code != 200:
        sys.exit(f'HTTP {r.status_code}: {r.text[:200]}')
    return r.json()


for name in sys.argv[1:]:
    hits = ask(action='wbsearchentities', search=name, language='en', uselang='en', limit=5).get('search', [])
    print(f'## {name}: {len(hits)}', flush=True)
    if not hits:
        continue
    ent = ask(action='wbgetentities', ids='|'.join(h['id'] for h in hits), props='claims|labels|descriptions', languages='en')['entities']
    for h in hits:
        e = ent[h['id']]
        c = [x['mainsnak'].get('datavalue', {}).get('value') for x in e.get('claims', {}).get('P625', [])]
        for v in c or [None]:
            print(f"   {h['id']}  {round(v['latitude'], 5) if v else '-'}, {round(v['longitude'], 5) if v else '-'}  {h.get('label')} | {(h.get('description') or '')[:90]}", flush=True)
