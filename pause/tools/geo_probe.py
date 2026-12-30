import requests, sys
r = requests.get('https://nominatim.openstreetmap.org/search', params={'q': sys.argv[2], 'format': 'jsonv2', 'limit': 6, 'countrycodes': sys.argv[1]},
                 headers={'User-Agent': 'atlas-geocode-check/1.0', 'Accept-Language': 'en'}, timeout=30)
print(r.status_code, dict(r.headers)); print(r.text[:600])
