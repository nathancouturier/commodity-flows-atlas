"""figures.py REPO   the figures that METHODOLOGY.md, docs/UPDATING.md and two tests state on the ports, computed from the tree as it is now."""
import json
import os
import sys
from datetime import date, timedelta

R = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(R, 'pipeline', 'freight'), os.path.join(R, 'pipeline', 'common'), os.path.join(R, 'pipeline', 'infrastructure'), os.path.join(R, 'pipeline')]
import portwatch_ports as P  # noqa: E402
import fetch_portwatch_port_traffic as S  # noqa: E402
import fetch_portwatch as FP  # noqa: E402

n, D = len(P.port_ids()), date(2026, 11, 25)


def last_week(end):
    return end - timedelta(days=6) if end.weekday() == 6 else P.monday(end) - timedelta(days=7)


def asked(today, files, lag):
    ids = [f'port{k}' for k in range(n)]
    docs = {i: {'start': P.iso(files - timedelta(weeks=300)), 'calls': {'tanker': [0] * 301}} for i in ids}
    return P.plan(ids, docs, set(), today, end=today - timedelta(days=lag))['requests']['total']


def after(today, weeks, a, b):
    return asked(today, last_week(today - timedelta(weeks=weeks) - timedelta(days=a)), b)


bounds = [P.weekly_request_bounds(n, D + timedelta(weeks=w), S.MAX_REQUESTS) for w in range(4)]
runs = [date(2026, 12, 2) + timedelta(weeks=w) for w in range(4)]
out = {'ids': n, 'least': min(b[0] for b in bounds), 'most': max(b[1] for b in bounds)}
moved = {after(t, 1, 4, 1) for t in runs}
out['moved'] = sorted(moved)
for name, w in (('one missed', 2), ('two', 3), ('three', 4)):
    got = {after(t, w, x, x) for t in runs for x in range(10)}
    out[name] = [min(got), max(got)]
lo, hi = FP.PAUSE_S
m = out['most']
out['pauses'] = f'{m * lo / 60:.1f} to {m * hi / 60:.1f} minutes'
out['in all'] = f'{m * (lo + 1) / 60:.2f} to {m * (hi + 1) / 60:.2f}'
ports = [f for f in json.load(open(os.path.join(R, 'data/infrastructure/ports.geojson')))['features']]
out['ports'] = len(ports)
meta = json.load(open(os.path.join(R, 'pipeline/cache/wpi_meta.json')))
out['wpi'] = {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in meta.items() if k in ('pending', 'published', 'counts', 'doubtful', 'absent')}
out['wpi counts'] = meta.get('counts')
print(json.dumps(out, indent=1, default=str))
