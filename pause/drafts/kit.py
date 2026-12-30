# the kit of the drafts: facts by their number in brief.py, and the sentences the layer uses
import json
import os

S = '/tmp/claude-0/s/448338169709/scratchpad'
OSM = 'The point is from OpenStreetMap.'
TOWN = 'The point is a nearby town, locality or area (OpenStreetMap), not the site itself.'
PW = 'Position and UN/LOCODE from the IMF PortWatch ports database.'
PWE = 'Position from the IMF PortWatch ports database; code of the trade engine.'
PWB = 'https://portwatch.imf.org/pages/'


def myb(slug, year=2024):
    return f'https://pubs.usgs.gov/myb/vol3/{year}/myb3-{year}-{slug}.pdf'


def cap(v, u, what, orig=None, est=False, y=2024, extra=''):
    """a capacity of the USGS facilities table; est: the figure is printed with the mark e"""
    return {'v': v, 'u': u, 'y': y, 'n': f"{what}, {'estimated ' if est else ''}annual capacity{extra}, basis not stated", **({'orig': orig} if orig else {})}


def fig(v, u, y=None, n=None, orig=None, planned=False):
    return {'v': v, 'u': u, **({'y': y} if y else {}), **({'n': n} if n else {}), **({'orig': orig} if orig else {}), **({'planned': True} if planned else {})}


def out(v, u, y, what, n, orig=None):
    return {'v': v, 'u': u, 'y': y, 'what': what, **({'n': n} if n else {}), **({'orig': orig} if orig else {})}


class Country:
    def __init__(self, iso, slug=None):
        self.iso, self.slug, self.sites, self.facts = iso, slug, [], {}
        p = f'{S}/drafts/frozen/{iso}.json'            # the copy the draft was written from: the numbers stay
        if not os.path.exists(p):
            p = f'{S}/research/first/{iso}.json'
        if os.path.exists(p):
            n = 0
            for s in json.load(open(p))['sites']:
                for f in s['facts']:
                    n += 1
                    self.facts[n] = f

    def url(self, n):
        return self.facts[n]['url']

    def own(self, n=None, s='trade-press', y=None, since=None, check=None, url=None):
        """owners from the page of fact n, another page than the figures"""
        return {**({'y': y} if y else {}), 'read': '2026-12', **({'since': since} if since else {}), 's': s, 'url': url or self.url(n), **({'check': check} if check else {})}

    def add(self, id, name, type, k, xy, page=None, s=None, url=None, **kw):
        """page: the number of the fact whose page carries the figures; otherwise the USGS chapter of the country"""
        d = dict(id=id, name=name, type=type, k=k, c=self.iso, **kw)
        d.setdefault('coord', 'site')
        d['s'] = s or 'usgs-myb'
        d['url'] = url or (self.url(page) if page else myb(self.slug))
        d.setdefault('read', '2026-12')
        if 'operator' in d and 'owner' not in d:
            d['owner'] = {'y': 2024}
        d['xy'] = xy
        self.pages(d)
        self.sites.append(d)

    def pages(self, d):
        """the pages behind the statements of a site: those of the facts it uses, then those of _src (a fact number or an address)"""
        urls = []
        for x in list(d.get('_use', [])) + list(d.get('_src', [])):
            n = x[0] if isinstance(x, tuple) else x
            assert isinstance(n, str) or n in self.facts, (self.iso, d['id'], n)
            u = n if isinstance(n, str) else self.url(n)
            if u not in urls:
                urls.append(u)
        d['_pages'] = urls

    def port(self, id, name, k, row, note, code, pageid, xy, engine=False, page=None, s=None, url=None, **kw):
        """a port with a PortWatch id; page: the fact whose page carries its figures (then s names that source, the note says where the point is from)"""
        d = dict(id=id, name=name, type='port', k=k, c=self.iso, locode=code, portwatch=row, note=f"{note} {PWE if engine else PW}",
                 coord='approx', s=s or 'portwatch-ports', url=url or (self.url(page) if page else PWB + pageid), read='2026-12' if page or url else '2026-11', xy=xy,
                 **{'status': 'not-stated', **kw})
        self.pages(d)
        self.sites.append(d)
