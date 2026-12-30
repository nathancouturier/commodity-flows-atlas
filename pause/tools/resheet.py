"""resheet.py DRAFT.py ISO3   after corrections: keeps the first sheet as research/sheets/<ISO3>-old.md, writes the new one, and
writes research/sheets/<ISO3>-changed.md with the new or changed statements alone, under their site, with the site's pages."""
import os, re, subprocess, sys
S = '/tmp/claude-0/s/448338169709/scratchpad'
draft, iso = sys.argv[1], sys.argv[2]
f = f'{S}/research/sheets/{iso}.md'; old = f'{S}/research/sheets/{iso}-old.md'
if not os.path.exists(old):
    os.rename(f, old)
subprocess.run([sys.executable, '-I', f'{S}/tools/sheets.py', draft, iso], check=True)
def blocks(p):
    out = []
    for b in open(p, encoding='utf-8').read().split('\n## ')[1:]:
        head, *rest = b.split('\n')
        out.append((head, [l for l in rest if re.match(r'\d+\. ', l)], [l for l in rest if l.startswith('- http')]))
    return out
strip = lambda l: re.sub(r'^\d+\. ', '', l)
was = {h: {strip(l) for l in ls} for h, ls, _ in blocks(old)}
n = 0
o = [f'# {iso}: the statements changed since the first sheet', '']
for h, ls, us in blocks(f):
    ch = [l for l in ls if strip(l) not in was.get(h, set())]
    if ch:
        n += len(ch); o += ['## ' + h, *ch, 'Pages:', *us, '']
open(f'{S}/research/sheets/{iso}-changed.md', 'w', encoding='utf-8').write('\n'.join(o))
print(iso, n, 'changed statements')
