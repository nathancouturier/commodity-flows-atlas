"""Print the readable text of an HTML file given as argument (run with python3 -I)."""
import sys, html.parser, re
class P(html.parser.HTMLParser):
    SKIP={'script','style','noscript','svg','template'}
    BLOCK={'p','div','br','li','tr','h1','h2','h3','h4','h5','h6','section','article','table','ul','ol','header','footer','title','time'}
    def __init__(s):
        super().__init__(convert_charrefs=True); s.o=[]; s.k=0
    def handle_starttag(s,t,a):
        if t in s.SKIP: s.k+=1
        if t in s.BLOCK: s.o.append('\n')
        if t in ('td','th'): s.o.append(' | ')
        d=dict(a)
        if t=='meta' and (d.get('property') or d.get('name') or '') in ('article:published_time','article:modified_time','og:updated_time','date','pubdate','og:title','og:description','description'):
            s.o.append('\n[meta %s] %s\n'%(d.get('property') or d.get('name'),d.get('content') or ''))
        if t=='time' and d.get('datetime'): s.o.append('[time %s] '%d['datetime'])
    def handle_startendtag(s,t,a): s.handle_starttag(t,a); s.k-= t in s.SKIP
    def handle_endtag(s,t):
        if t in s.SKIP and s.k>0: s.k-=1
        if t in s.BLOCK: s.o.append('\n')
    def handle_data(s,d):
        if not s.k: s.o.append(d)
raw=open(sys.argv[1],'rb').read()
m=re.search(rb'charset=["\']?([\w-]+)',raw[:4000]); enc=(m.group(1).decode() if m else 'utf-8')
try: t=raw.decode(enc,'replace')
except LookupError: t=raw.decode('utf-8','replace')
p=P(); p.feed(t); x=''.join(p.o)
x=re.sub(r'[ \t\xa0]+',' ',x); x=re.sub(r'\n\s*\n+','\n',x)
print(x.strip())
