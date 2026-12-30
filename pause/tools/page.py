"""page.py URL [regex]

Print the text of a public page (HTML or PDF), read with the project's own downloader (its plain, truthful client name).
With a regex: only the matching lines, two lines around each. The text is kept on the disk, so a second call does not ask the site again.
A refusal (HTTP 401, 402, 403, 451, a captcha or login page) is final: look for another source. A host that refused once is not asked again.
"""
import hashlib
import os
import re
import subprocess
import sys
from urllib.parse import urlsplit

REPO = '/home/user/commodity-flows-atlas'
S = '/tmp/claude-0/s/448338169709/scratchpad'
sys.path.insert(0, REPO + '/pipeline')
from common import fetch  # noqa: E402

REFUSED = os.path.join(S, 'research', 'refused_hosts.txt')


def refused():
    return {l.split()[0] for l in open(REFUSED) if l.strip()} if os.path.exists(REFUSED) else set()


def main():
    url = sys.argv[1]
    rx = sys.argv[2] if len(sys.argv) > 2 else None
    host = urlsplit(url).netloc.lower()
    d = os.path.join(S, 'research', 'pages', hashlib.sha1(url.encode()).hexdigest()[:16])
    txt = os.path.join(d, 'text.txt')
    if not os.path.exists(txt):
        if host in refused():
            print(f'NOT READ: {host} has refused before: use another source')
            sys.exit(1)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'url.txt'), 'w').write(url + '\n')
        try:
            r = fetch.request(url, attempts=1, timeout=(15, 45))
        except fetch.FetchError as e:
            print('NOT READ:', e)
            if re.search(r'\b(401|402|403|451)\b', str(e)):
                open(REFUSED, 'a').write(f'{host} {e}\n')
            sys.exit(1)
        body = os.path.join(d, 'body')
        open(body, 'wb').write(r.content)
        if r.content[:1024].lstrip()[:4] == b'%PDF':
            subprocess.run(['pdftotext', '-layout', body, txt], check=True)
        else:
            out = subprocess.run([sys.executable, '-I', S + '/tools/html2text.py', body], capture_output=True, text=True)
            open(txt, 'w').write(out.stdout)
        open(os.path.join(d, 'final_url.txt'), 'w').write(r.url + '\n')
    t = open(txt, errors='replace').read()
    print(f'[{len(t)} characters] {txt}')
    if not rx:
        print(t[:12000])
        return
    lines, keep = t.split('\n'), set()
    for i, l in enumerate(lines):
        if re.search(rx, l, re.I):
            keep.update(range(max(0, i - 2), min(len(lines), i + 3)))
    last, n = None, 0
    for i in sorted(keep):
        if last is not None and i != last + 1:
            print('--')
        print(f'{i + 1}: {lines[i][:600]}')
        last = i
        n += 1
        if n > 160:
            print('... more matches; narrow the regex')
            break


main()
