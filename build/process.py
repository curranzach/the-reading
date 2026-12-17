import sys,os,json,math,subprocess,hashlib,numpy as np
sys.path.insert(0,os.path.dirname(__file__)); import align, fa, which
W=sys.argv[1]; OUT=sys.argv[2]
NARR=[('S','souer',''),('H','hays','_H'),('G','gilbert','_G')]
SR=22050
GAP=0.5
def fetch(url,path):
    if not os.path.exists(path):
        tmp=path+'.part'; subprocess.run(['curl','-sfL','--retry','4','-m','300','-o',tmp,url],check=True); os.rename(tmp,path)
def units_for(vs,use_acro,lead=False):
    U=[(12,1,'drop',-1)] if lead else [];  # (chars,lines,kind,verse_index)
    for i,(n,lines,sup,acro) in enumerate(vs):
        if acro and use_acro: U.append((len(acro)+2,1,'drop',i))
        if sup:
            U.append((sum(len(l) for l in lines[:sup]),sup,'head',i))
            rest=lines[sup:]; U.append((sum(len(l) for l in rest),max(1,len(rest)),'main',i))
        else: U.append((sum(len(l) for l in lines),len(lines),'main',i))
    return U
def run_align(db,vs,booklead=False):
    out=[]
    variants=[(a,l) for a in ([False,True] if any(v[3] for v in vs) else [False]) for l in ([False,True] if booklead else [False])]
    for use_acro,lead in variants:
        U=units_for(vs,use_acro,lead)
        r=align.align([(c,l) for c,l,_,_ in U],db)
        if r is None: continue
        # score: mean squared log deviation of durations vs fitted rate
        segs=r['verses']; rate=r['rate']
        sc=np.mean([math.log(max(s['b']-s['a'],.05)/(rate*(c+9*(l-1))))**2 for s,(c,l,_,_) in zip(segs,U)])
        V=[None]*len(vs)
        for sg,(c,l,k,i) in zip(r['verses'],U):
            if k=='drop': continue
            if V[i] is None: V[i]={'a':sg['a'],'b':sg['b'],'g0':sg['gap_before'],'g1':sg['gap_after']}
            else: V[i]['b']=sg['b']; V[i]['g1']=sg['gap_after']
        out.append({'v':V,'fit':sc,'intro':r['intro']})
    return sorted(out,key=lambda o:o['fit'])
def load_full(path):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.float32)

import re
def pieces_of(lines,sup):
    if len(lines)>1: return lines,True
    t=lines[0]; ps=[p for p in re.findall(r'[^,;:.?!—]+[,;:.?!—”’)]*\s*',t) if p.strip()]
    out=[]
    for p in ps:
        if out and (len(p)<14 or len(out[-1])<14): out[-1]+=p
        else: out.append(p)
    return [p.strip() for p in out] or [t],False
def piece_times(c,pcs,lead):
    P=len(pcs)
    if P==1: return [0.0]
    h=int(SR*.01); n=c.size//h; db=10*np.log10((c[:n*h].reshape(n,h)**2).mean(1)+1e-10)
    thr=max(db.max()-36,np.percentile(db,10)+5); q=db<thr
    cands=[];i=0
    while i<n:
        if q[i]:
            j=i
            while j<n and q[j]: j+=1
            if j-i>=7 and i*0.01>lead+0.2 and j<n-5: cands.append((i*.01,j*.01))
            i=j
        else: i+=1
    D=c.size/SR; s0=lead; s1=D
    L=[len(p) for p in pcs]; tot=sum(L)
    if len(cands)<P-1: # proportional fallback
        out=[];acc=0
        for l in L: out.append(round(s0+(s1-s0)*acc/tot,2)); acc+=l
        return out
    K=len(cands); INF=1e18; sig=.45
    e=[(s1-s0)*l/tot for l in L]
    dp=np.full((P-1,K),INF); bp=np.zeros((P-1,K),int)
    gr=[1.4*math.log(max(b-a,.05)/.15) for a,b in cands]
    for k in range(K):
        d=cands[k][0]-s0
        if d>0.1: dp[0][k]=math.log(d/e[0])**2/(2*sig*sig)-gr[k]
    for j in range(1,P-1):
        for k in range(j,K):
            best=INF;bk=0
            for kp in range(j-1,k):
                if dp[j-1][kp]>=INF: continue
                d=cands[k][0]-cands[kp][1]
                if d<=0.1: continue
                v=dp[j-1][kp]+math.log(d/e[j])**2/(2*sig*sig)
                if v<best: best=v;bk=kp
            dp[j][k]=best-gr[k]; bp[j][k]=bk
    best=INF;bk=-1
    for k in range(K):
        if dp[P-2][k]>=INF: continue
        d=s1-cands[k][1]
        if d<=0.1: continue
        v=dp[P-2][k]+math.log(d/e[P-1])**2/(2*sig*sig)
        if v<best: best=v;bk=k
    if bk<0:
        out=[];acc=0
        for l in L: out.append(round(s0+(s1-s0)*acc/tot,2)); acc+=l
        return out
    ks=[bk]
    for j in range(P-2,0,-1): ks.append(bp[j][ks[-1]])
    ks=ks[::-1]
    return [0.0]+[round(cands[k][1]-0.05,2) for k in ks]
def chapter(job):
    bi,ci=job
    T=json.load(open(f'{W}/text.json')); B=T['books'][bi]; vs=B['chapters'][ci]; ch=ci+1
    res={}; x16={}
    for key,folder,suf in NARR:
        fn=f"BSB_{B['num']:02d}_{B['code']}_{ch:03d}{suf}.mp3"; p=f'{W}/mp3/{fn}'
        fetch(f'https://openbible.com/audio/{folder}/{fn}',p)
        x,sr=align.load(p); db=align.envelope(x,sr)
        a=run_align(db,vs,B['slug']=='psalms' and ch in (1,42,73,90,107))
        if a: res[key]=a[0]; res[key]['path']=p; res[key]['alts']=a; x16[key]=(x*32767).astype(np.int16)
    keys=list(res)
    sh=lambda o:(lambda d:d/d.sum())(np.array([v['b']-v['a'] for v in o['v']]))
    if len(keys)==3:
        for k in keys*2:
            others=np.median(np.array([sh(res[j]) for j in keys if j!=k]),axis=0)
            res[k]=dict(min(res[k]['alts'],key=lambda o:np.mean(np.abs(sh(o)/others-1))),path=res[k]['path'],alts=res[k]['alts'])
    n=len(vs)
    durs={k:np.array([v['b']-v['a'] for v in res[k]['v']]) for k in keys}
    shares={k:durs[k]/durs[k].sum() for k in keys}
    med=np.median(np.array([shares[k] for k in keys]),axis=0) if keys else None
    ok={}
    for k in keys:
        dev=np.abs(shares[k]/med-1)
        g0=np.array([v['g0'] if v['g0'] is not None else 9 for v in res[k]['v']])
        g1=np.array([v['g1'] if v['g1'] is not None else 9 for v in res[k]['v']])
        ok[k]=(dev<0.25)&(g0>=0.2)&(g1>=0.2)
        res[k]['dev']=dev
    # choose narrator per verse
    h=int(hashlib.md5(f'{bi}-{ch}'.encode()).hexdigest(),16)
    order=['S','H','G']; pick=[]; prev=None; flagged=0; heard_bad=0
    for i in range(n):
        cands=[k for k in keys if ok[k][i] and k!=prev]
        if not cands: cands=[k for k in keys if ok[k][i]]
        if not cands:
            flagged+=1; cands=sorted(keys,key=lambda k:res[k]['dev'][i])[:1]
            if len(keys)>1 and cands[0]==prev: cands=sorted([k for k in keys if k!=prev],key=lambda k:res[k]['dev'][i])[:1]
        rot=order[(h+i*7)%3:]+order[:(h+i*7)%3]
        cands=sorted(cands,key=lambda k:rot.index(k))
        rest=sorted([k for k in keys if k not in cands],key=lambda k:(k==prev,res[k]['dev'][i]))
        texts=[' '.join(vs[j][1]) if 0<=j<n else None for j in (i-1,i,i+1)]
        c=None; maybe=None
        for k in cands+rest:
            vv=res[k]['v'][i]; clip=x16[k][int(vv['a']*16000):int(vv['b']*16000)]
            w=which.which(clip,texts)
            if w==1: c=k; break
            if w is None and maybe is None: maybe=k
        if c is None:
            c=maybe or cands[0]; heard_bad+=1 if maybe is None else 0
        pick.append(c); prev=c
    # cut, level, concatenate
    full={k:load_full(res[k]['path']) for k in set(pick)}
    meta=[]; nfa=0
    for i,k in enumerate(pick):
        v=res[k]['v'][i]; x=full[k]
        lead=min(.06,(v['g0'] or .2)/2); tail=min(.16,(v['g1'] or .3)/2)
        s=max(0,int((v['a']-lead)*SR)); e=min(x.size,int((v['b']+tail)*SR))
        c=x[s:e].copy()
        fr=int(.02*SR); m=c[:c.size//fr*fr].reshape(-1,fr); rms=np.sqrt((m**2).mean(1)+1e-12)
        act=rms[rms>rms.max()*0.1]; r=np.sqrt((act**2).mean()) if act.size else 1e-3
        g=min(10**(-20/20)/r, 0.97/max(1e-4,np.abs(c).max()))
        c*=g; f=int(.012*SR); c[:f]*=np.linspace(0,1,f); c[-f:]*=np.linspace(1,0,f)
        pcs,poem=pieces_of(vs[i][1],vs[i][2])
        tm=piece_times(c,pcs,lead)
        if len(pcs)>1:
            x16=(np.interp(np.arange(0,c.size/SR,1/16000),np.arange(c.size)/SR,c)*32767).astype(np.int16)
            on=fa.piece_onsets(x16,pcs)
            if on and None not in on and all(b2>a2 for a2,b2 in zip(on,on[1:])): tm=[0.0]+[round(max(0,t-0.08),2) for t in on[1:]]; nfa+=1
        name=f"a/{B['slug']}/{ch}-{vs[i][0]}.mp3"
        os.makedirs(f"{OUT}/a/{B['slug']}",exist_ok=True)
        subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','libmp3lame','-b:a','32k','-ar',str(SR),f'{OUT}/{name}'],input=c.tobytes(),check=True)
        meta.append([vs[i][0],round(c.size/SR,3),k,pcs,tm,1 if poem else 0])
    st={'book':bi,'ch':ch,'n':n,'flagged':flagged,'okfrac':{k:float(ok[k].mean()) for k in keys},'fit':{k:round(res[k]['fit'],3) for k in keys},'intro':{k:[res[k]['intro']['a'],res[k]['intro']['b']] for k in keys}}
    st['fa']=nfa; st['heard_bad']=heard_bad
    return {'verses':meta,'stats':st}
if __name__=='__main__':
    from multiprocessing import Pool
    os.makedirs(f'{W}/mp3',exist_ok=True); os.makedirs(f'{OUT}/a',exist_ok=True)
    T=json.load(open(f'{W}/text.json'))
    sel=sys.argv[3] if len(sys.argv)>3 else None
    jobs=[(bi,ci) for bi,b in enumerate(T['books']) for ci in range(len(b['chapters']))]
    if sel: jobs=[j for j in jobs if f'{j[0]}:{j[1]+1}' in sel.split(',')]
    results={}
    if os.path.exists(f'{W}/results.json'): results=json.load(open(f'{W}/results.json'))
    with Pool(int(os.environ.get('NP','4'))) as p:
        for r in p.imap_unordered(chapter,jobs):
            st=r['stats']; results[f"{st['book']}:{st['ch']}"]=r
            print(st['book'],st['ch'],'n',st['n'],'flag',st['flagged'],'ok',{k:round(v,2) for k,v in st['okfrac'].items()},flush=True)
            json.dump(results,open(f'{W}/results.json','w'))
