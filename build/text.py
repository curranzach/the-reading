# scrape BSB chapter text (with poetry lines) from openbible.com/bsb pages
import re,html,json,sys,os,subprocess
from html.parser import HTMLParser
BOOKS=[('psalms','Psalms','Psalm',19,'Psa',150),('proverbs','Proverbs','Proverbs',20,'Pro',31),('isaiah','Isaiah','Isaiah',23,'Isa',66),('mark','Mark','Mark',41,'Mrk',16),('romans','Romans','Romans',45,'Rom',16)]
W=sys.argv[1]
class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.v={}; s.cur=None; s.skip=0; s.stack=[]; s.inb=False; s.inref=False; s.hdg=False; s.stop=False; s.pend=[]; s.newline=False; s.sup={}; s.acroOn=False; s.lastp=''; s.acro={}; s.acroPend=''
    def handle_starttag(s,t,a):
        a=dict(a); c=a.get('class','')
        if s.stop: return
        if t=='div' and a.get('id') in ('fnlink','botbox'): s.stop=True; return
        if t=='span':
            if c in('fn','cross'): s.skip+=1; s.stack.append('skip')
            elif c=='reftext': s.inref=True; s.stack.append('ref')
            else: s.stack.append('x')
        if t=='p':
            s.acroOn = c=='acrostic'
            s.hdg = c in ('hdg','subhdg','acrostic','suphdg') or (c=='pshdg' and s.lastp=='suphdg')
            s.lastp=c
            s.newline=True
        if t=='br' and s.hdg: pass
        if t=='b' and s.inref: s.inb=True; s.bnum=''
    def handle_endtag(s,t):
        if s.stop: return
        if t=='span' and s.stack:
            k=s.stack.pop()
            if k=='skip': s.skip-=1
            if k=='ref': s.inref=False
        if t=='b' and s.inb:
            s.inb=False
            if s.bnum.strip().isdigit():
                n=int(s.bnum); s.cur=n; s.v[n]=[[]]
                s.sup[n]=len(s.pend); s.acro[n]=s.acroPend; s.acroPend=''
                if s.pend: s.v[n]=[[x] for x in s.pend]+[[]]; s.pend=[]
                s.newline=False
            else:
                s.cur='pre'; s.pre=[]; s.newline=False
    def handle_data(s,d):
        if s.stop: return
        if s.inb: s.bnum+=d; return
        if s.acroOn and d.strip().isascii() and d.strip(): s.acroPend=d.strip().title()
        if s.skip or s.hdg or s.inref: return
        if s.cur is None: return
        if s.cur=='pre':
            t=d.strip()
            if t: s.pend.append(t)
            return
        if s.newline and s.v[s.cur][-1]: s.v[s.cur].append([])
        s.newline=False
        s.v[s.cur][-1].append(d)
def clean(x): return re.sub(r'\s+',' ',html.unescape(''.join(x))).replace(' ','').strip()
out={'books':[]}
for slug,name,single,num,code,nch in BOOKS:
    chs=[]
    for c in range(1,nch+1):
        f=f'{W}/html/{slug}_{c}.htm'
        if not os.path.exists(f):
            subprocess.run(['curl','-sL','-m','60','-o',f,f'https://openbible.com/bsb/{slug}/{c}.htm'],check=True)
        p=P(); p.feed(open(f,encoding='utf-8',errors='replace').read())
        vs=[]
        for n in sorted(p.v):
            lines=[clean(l) for l in p.v[n]]; lines=[l for l in lines if l]
            vs.append([n,lines,p.sup.get(n,0),p.acro.get(n,'')])
        nums=[v[0] for v in vs]
        if nums!=list(range(1,len(nums)+1)): print('GAP',slug,c,nums[:5],'...',file=sys.stderr)
        chs.append(vs)
    out['books'].append({'slug':slug,'name':name,'single':single,'num':num,'code':code,'chapters':chs})
    print(name,len(chs),sum(len(c) for c in chs),'verses',file=sys.stderr)
json.dump(out,open(f'{W}/text.json','w'),ensure_ascii=False)
