#!/usr/bin/env python3
"""notok.py FILE...   the statements of a sheet check that are not ok, with the statement itself"""
import json, sys, os, re, collections
S='/tmp/claude-0/s/448338169709/scratchpad/research'
for f in sys.argv[1:]:
    d=json.load(open(f'{S}/second/{f}.json'))
    d=d if isinstance(d,list) else d.get('answers') or d.get('statements')
    c=collections.Counter(x.get('verdict') for x in d)
    print('=====',f,len(d),dict(c))
    iso=f[:3]
    sh={}
    p=f'{S}/sheets/{iso}.md'
    if os.path.exists(p):
        for line in open(p,encoding='utf-8'):
            m=re.match(r'\s*(\d+)\.\s+(.*)',line)
            if m: sh[int(m.group(1))]=m.group(2)
    for x in d:
        if x.get('verdict')!='ok':
            n=x.get('n')
            print(f"-- {n} [{x.get('verdict')}] {sh.get(int(n) if str(n).isdigit() else n,'?')[:700]}")
            print('   ->',(x.get('remark') or '')[:900])
            print('   ',(x.get('page') or '')[:160])
