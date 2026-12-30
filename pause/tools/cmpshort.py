"""cmpshort.py ISO3 [from] [to]   the comparison file runs/cmp-<ISO3>.txt in short form: my answer, the second reader's, the remark."""
import re, sys
S = '/tmp/claude-0/s/448338169709/scratchpad'
iso = sys.argv[1]; a = int(sys.argv[2]) if len(sys.argv) > 2 else 1; b = int(sys.argv[3]) if len(sys.argv) > 3 else 999
t = '\n' + open(f'{S}/runs/cmp-{iso}.txt').read()
for blk in t.split(f'\n{iso}-')[1:]:
    head, *rest = blk.split('\n')
    n = int(re.match(r'\d+', head).group())
    if not a <= n <= b:
        continue
    mine = [l for l in rest if l.strip().startswith('MINE')]
    sec = [l for l in rest if l.strip().startswith('SECOND')]
    rem = [l for l in rest if l.strip().startswith('remark')]
    m = ' ## '.join(re.sub(r", 'quote': .*$", '', x).replace('MINE', '').strip()[:300] for x in mine)
    print(f'{iso}-{head[:46]} | {m[:460]}')
    print('    S:', (sec[0].strip()[6:] if sec else '')[:420])
    if rem:
        print('    r:', rem[0].strip()[8:][:260])
