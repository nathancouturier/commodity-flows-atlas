"""geo.py FILE   one query per line: COUNTRYCODE2 <tab> query. Prints what OpenStreetMap (Nominatim) holds; answers are kept on the disk.
One request every 3 seconds, a generic client name; a second error in a row ends the run (the service is not pressed)."""
import hashlib, json, os, sys, time
import requests
S = '/tmp/claude-0/s/448338169709/scratchpad'
C = S + '/research/geo'; os.makedirs(C, exist_ok=True)
last = 0; bad = 0
for line in open(sys.argv[1]):
    line = line.rstrip('\n')
    if not line or line.startswith('#'): continue
    cc, q = line.split('\t')
    f = os.path.join(C, hashlib.sha1(line.encode()).hexdigest()[:16] + '.json')
    if not os.path.exists(f):
        time.sleep(max(0, 5 - (time.time() - last))); last = time.time()
        r = requests.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format': 'jsonv2', 'limit': 6, **({'countrycodes': cc} if cc != '-' else {})},
                         headers={'User-Agent': 'atlas-geocode-check/1.0', 'Accept-Language': 'en'}, timeout=30)
        if r.status_code != 200:
            print('HTTP', r.status_code, q, '|', r.headers.get('Server'), r.headers.get('Retry-After'), r.text[:1500].replace(chr(10),' '), flush=True); bad += 1
            if bad > 1 or r.status_code in (401, 403, 429): break
            time.sleep(60); continue
        bad = 0
        json.dump(r.json(), open(f, 'w'))
    a = json.load(open(f))
    print(f'## {cc} {q}: {len(a)}')
    for x in a[:6]:
        print(f"   {float(x['lat']):.5f}, {float(x['lon']):.5f}  {x['category']}/{x['type']}  {x['osm_type'][0]}{x['osm_id']}  {x['display_name'][:110]}", flush=True)
