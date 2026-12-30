"""counts.py REPO [--write]   the counts that the texts and two tests state on the ports, computed from the tree, and put in the texts.
Texts: METHODOLOGY.md (sections 5, 11 and the count of the pipelines), docs/UPDATING.md (Port traffic); tests: test_portwatch_port_traffic.py.
Without --write it prints what it would change. Each replacement must match exactly once."""
import json
import os
import re
import subprocess
import sys
from datetime import date, timedelta

R = os.path.abspath(sys.argv[1])
WRITE = '--write' in sys.argv
sys.path[:0] = [os.path.join(R, 'pipeline', d) for d in ('freight', 'common', 'infrastructure')] + [os.path.join(R, 'pipeline')]
import portwatch_ports as P  # noqa: E402
import portwatch_pairs as PP  # noqa: E402
import fetch_portwatch_port_traffic as S  # noqa: E402
import fetch_portwatch as FP  # noqa: E402

assets = PP.load_assets()
res = PP.pair_all(assets, PP.load_table())
s = PP.summary(res)
rep = [x for x in res if x['outcome'] == 'has' and x['gives'] == x['have']]
kept = [x for x in res if x['outcome'] == 'has' and x['gives'] != x['have']]
r1, r2 = sum(x['rule'] == 'R1' for x in rep), sum(x['rule'] == 'R2' for x in rep)
without = s['assets'] - s['with_id']
LANE = 'Commodities: the lane pages of the atlas that name this port.'
lane = sum(LANE in (a['properties'].get('note') or '') for a in assets)
wpi = json.load(open(f'{R}/pipeline/cache/wpi_meta.json'))
wc = wpi['counts']
published = wc['sure_code'] + wc['sure_name'] + wc['sure_review']
wrows = {l.split(',')[0] for l in open(f'{R}/pipeline/cache/wpi_ports.csv', encoding='utf-8')}
lane_wpi = sum(LANE in (a['properties'].get('note') or '') and a['properties']['id'] in wrows for a in assets)
pipes = json.load(open(f'{R}/data/infrastructure/pipelines.geojson'))['features']
print('pairs', s, 'reproduced', len(rep), (r1, r2), 'kept', len(kept), 'lane ports', lane, 'of them with a wpi entry', lane_wpi, 'wpi', wc, 'pipelines', len(pipes))
assert s['new'] == 0 and s['shared'] == 0, 'a port that the rule can pair has no id'
rep_out = subprocess.run([f'{R}/.venv/bin/python', '-I', 'pipeline/infrastructure/lane_ports.py', '--report'], cwd=R, capture_output=True, text=True).stdout
m = re.search(r'Pair-end tonnage with a page: before ([\d.]+)% of (\d+) kt, after ([\d.]+)%', rep_out)
c = re.search(r'Countries that have a lane: (\d+); with a port asset before (\d+) \(without \d+\), after (\d+)', rep_out)
print(m.group(0)); print(c.group(0)); print('\n'.join(rep_out.splitlines()[:14]))

n, D = s['with_id'], date(2026, 11, 25)


def last_week(end):
    return end - timedelta(days=6) if end.weekday() == 6 else P.monday(end) - timedelta(days=7)


def asked(today, files, lag):
    ids = [f'port{k}' for k in range(n)]
    docs = {i: {'start': P.iso(files - timedelta(weeks=300)), 'calls': {'tanker': [0] * 301}} for i in ids}
    return P.plan(ids, docs, set(), today, end=today - timedelta(days=lag))['requests']['total']


def after(today, weeks, a, b):
    return asked(today, last_week(today - timedelta(weeks=weeks) - timedelta(days=a)), b)


bounds = [P.weekly_request_bounds(n, D + timedelta(weeks=w), S.MAX_REQUESTS) for w in range(4)]
least, most = min(b[0] for b in bounds), max(b[1] for b in bounds)
runs = [date(2026, 12, 2) + timedelta(weeks=w) for w in range(4)]
normal = {after(t, 1, x, x) for t in runs for x in range(10)}
moved = sorted({after(t, 1, 4, 1) for t in runs})
missed = [(min(g), max(g)) for g in ({after(t, w, x, x) for t in runs for x in range(10)} for w in (2, 3, 4))]
lo, hi = FP.PAUSE_S
print('ids', n, 'n % 4 =', n % 4, 'normal', sorted(normal), 'bounds', (least, most), 'moved', moved, 'missed', missed, 'ceiling', S.MAX_REQUESTS)
two = 'or'.join([f'{least} ', f' {most}']) if least != most else str(least)
print('two figures' if least != most else 'ONE FIGURE: the sentence and the test change shape')


def edit(path, pairs):
    p = os.path.join(R, path)
    t = open(p, encoding='utf-8').read()
    for pat, new in pairs:
        hits = re.findall(pat, t)
        assert len(hits) == 1, (path, pat, len(hits))
        old = re.search(pat, t).group(0)
        if old != new:
            print(f'{path}:\n  - {" ".join(old.split())}\n  + {" ".join(new.split())}')
        t = re.sub(pat, lambda _: new, t)
    if WRITE:
        open(p, 'w', encoding='utf-8').write(t)


req = f'{least} or {most}' if least != most else f'{least}'
edit('METHODOLOGY.md', [
    (r'Of the \d+ ports, \d+ have an id: the rule reproduces \d+ of them \(\d+ by UN/LOCODE, \d+ by name\), and the other\n    \d+ were paired',
     f'Of the {s["assets"]} ports, {n} have an id: the rule reproduces {len(rep)} of them ({r1} by UN/LOCODE, {r2} by name), and the other\n    {len(kept)} were paired'),
    (r'Of the \d+ without an id, \d+ have a row near them that the rule cannot pair and \d+ have no PortWatch port of their',
     f'Of the {without} without an id, {s["unpaired"]} have a row near them that the rule cannot pair and {s["none"]} have no PortWatch port of their'),
    (r'Of the \d+, \d+ are the ports added for the lanes', f'Of the {s["unpaired"]}, {lane} are the ports added for the lanes'),
    (r'A normal weekly run asks for [\d or]+ requests and never more than', f'A normal weekly run asks for {req} requests and never more than'),
    (r'Each of the \d+ ports of the atlas is compared', f'Each of the {s["assets"]} ports of the atlas is compared'),
    (r'Of the \d+ ports, \d+ have an entry\n\(\d+ by code, \d+ by name and \d+ by review\), \d+ are doubtful, \d+ have no match and \d+, added since the file was read, have not been looked for; the \d+ without an entry',
     f'Of the {wc["ports"]} ports, {published} have an entry\n({wc["sure_code"]} by code, {wc["sure_name"]} by name and {wc["sure_review"]} by review), {wc["doubtful"]} are doubtful, {wc["none"]} have no match and {wc["pending"]}, added since the file was read, have not been looked for; the {wc["ports"] - published} without an entry'),
    (r'the pair-end tonnage that has a page is [\d.]+% of [\d,]+ kt, against [\d.]+% without these ports, and \d+ of the \d+ countries that have a lane have a port asset, against \d+',
     f'the pair-end tonnage that has a page is {m.group(3)}% of {int(m.group(2)):,} kt, against {m.group(1)}% without these ports, and {c.group(3)} of the {c.group(1)} countries that have a lane have a port asset, against {c.group(2)}'),
    (r'\d+ of the \d+ have\na World Port Index entry', f'{lane_wpi} of the {lane} have\na World Port Index entry'),
    (r'of the \d+ pipelines of `data/infrastructure/pipelines\.geojson` lie at sea', f'of the {len(pipes)} pipelines of `data/infrastructure/pipelines.geojson` lie at sea'),
])
def said(v):
    return f'{min(v)} or {max(v)}' if max(v) > min(v) else f'{min(v)}'


assert max(moved) - min(moved) <= 1 and set(normal) == {least, most}
tail = (f'the same number in\n  each quarter of the {n} ports)' if least == most else f'which of the two follows from\n  the quarter: {n} ports do not divide by four)')
edit('docs/UPDATING.md', [
    (r'\*\*[\d or]+ requests\*\* in a normal week', f'**{said((least, most))} requests** in a normal week'),
    (r'(?:the same number in\n  each quarter of the \d+ ports\)|which of the two follows from\n  the quarter: \d+ ports do not divide by four\))', tail),
    (r'the run asks for [\d or]+ requests;', f'the run asks for {said(moved)} requests;'),
    (r'after one missed week \d+ to \d+, after two \d+ to \d+, after three \d+ to \d+\.', f'after one missed week {missed[0][0]} to {missed[0][1]}, after two {missed[1][0]} to {missed[1][1]}, after three {missed[2][0]} to {missed[2][1]}.'),
    (r'a normal run of \d+ requests is \d+ pauses, [\d.]+ to [\d.]+ minutes, \d+ to \d+ minutes in all',
     f'a normal run of {most} requests is {most} pauses, {most * lo / 60:.1f} to {most * hi / 60:.1f} minutes, {round(most * (lo + 1) / 60)} to {-(-(most * (hi + 1)) // 60):.0f} minutes in all'),
])
edit('pipeline/tests/test_portwatch_port_traffic.py', [(r'    NORMAL = \(\d+, \d+\) ', f'    NORMAL = ({least}, {most}) ')])
if WRITE:
    print('written')
