import os, sys
from datetime import date, timedelta
R='/home/user/commodity-flows-atlas'
sys.path[:0] = [os.path.join(R, 'pipeline', d) for d in ('freight', 'common', 'infrastructure')]
import portwatch_ports as P
def last_week(end): return end - timedelta(days=6) if end.weekday() == 6 else P.monday(end) - timedelta(days=7)
def asked(n, today, files, lag):
    ids = [f'port{k}' for k in range(n)]
    docs = {i: {'start': P.iso(files - timedelta(weeks=300)), 'calls': {'tanker': [0] * 301}} for i in ids}
    return P.plan(ids, docs, set(), today, end=today - timedelta(days=lag))['requests']['total']
def after(n, today, weeks, a, b): return asked(n, today, last_week(today - timedelta(weeks=weeks) - timedelta(days=a)), b)
runs = [date(2026, 12, 2) + timedelta(weeks=w) for w in range(4)]
for n in [int(x) for x in sys.argv[1:]]:
    normal = {after(n, t, 1, x, x) for t in runs for x in (0, 3, 4, 9)}
    moved = {after(n, t, 1, 4, 1) for t in runs}
    miss = [(min(g), max(g)) for g in ({after(n, t, w, x, x) for t in runs for x in range(10)} for w in (2, 3, 4))]
    print(n, n % 4, sorted(normal), 'moved', sorted(moved), 'missed', miss, flush=True)
