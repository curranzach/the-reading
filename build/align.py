import numpy as np, math, subprocess
HOP=0.01
def load(f,sr=16000):
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768,sr
def envelope(x,sr):
    h=int(sr*HOP); n=len(x)//h
    return 10*np.log10((x[:n*h].reshape(n,h)**2).mean(1)+1e-10)
def silences(db,minlen=0.12):
    thr=max(np.percentile(db,95)-34,np.percentile(db,5)+6)
    q=db<thr
    # close tiny speech blips (<40ms) inside silence
    out=[];i=0;n=len(q)
    while i<n:
        if q[i]:
            j=i
            while j<n and (q[j] or (j+4<n and q[j+1:j+5].sum()>=3 and not q[j:j+4].all() and False)): j+=1
            if (j-i)*HOP>=minlen: out.append([i*HOP,j*HOP])
            i=j
        else: i+=1
    return out,thr
def align(units,db,intro_chars=14,sigma=0.32,beta=2.2):
    """units: list of (chars, lines). returns list of (start,end) speech spans for each unit, plus intro span"""
    sil,thr=silences(db)
    T=len(db)*HOP
    # speech region
    sp=np.where(db>=thr)[0]
    s0,s1=sp[0]*HOP,(sp[-1]+1)*HOP
    cands=[(a,b) for a,b in sil if a>s0+0.05 and b<s1-0.05]
    K=len(cands); n=len(units)
    w=[intro_chars]+[c+9*(l-1) for c,l in units]
    W=sum(w[1:])
    def run(r,ri):
        exp=[ri]+[r*x for x in w[1:]]
        INF=1e18
        # positions: boundary j (0..n-1) is between segment j and j+1
        dp=np.full((n,K),INF); bp=np.full((n,K),-1,int)
        gapr=[beta*math.log(max(b-a,0.05)/0.28) for a,b in cands]
        def segcost(d,e,first=False):
            if d<=0.05: return INF
            s=sigma*(2.2 if first else 1)
            return (math.log(d/e))**2/(2*s*s)
        for k in range(K):
            d=cands[k][0]-s0
            dp[0][k]=segcost(d,exp[0],True)-gapr[k]
        starts=[c[1] for c in cands]; ends=[c[0] for c in cands]
        for j in range(1,n):
            e=exp[j]; lo_d=e/3.5; hi_d=e*3.5
            prev=dp[j-1]
            kp_lo=0
            for k in range(j,K):
                best=INF;bk=-1
                ek=ends[k]
                # iterate k' backwards while duration <= hi_d
                kp=k-1
                while kp>=j-1:
                    d=ek-starts[kp]
                    if d>hi_d: break
                    if d>=lo_d and prev[kp]<INF:
                        c=prev[kp]+(math.log(d/e))**2/(2*sigma*sigma)
                        if c<best: best=c;bk=kp
                    kp-=1
                if bk>=0: dp[j][k]=best-gapr[k]; bp[j][k]=bk
        # final segment
        best=INF;bk=-1;e=exp[n]
        for k in range(K):
            if dp[n-1][k]>=INF: continue
            d=s1-cands[k][1]
            if d<e/3.5 or d>e*3.5: continue
            c=dp[n-1][k]+(math.log(d/e))**2/(2*sigma*sigma)
            if c<best: best=c;bk=k
        if bk<0: return None,None
        ks=[bk]
        for j in range(n-1,0,-1): ks.append(bp[j][ks[-1]])
        ks=ks[::-1]
        spans=[];prev=s0
        for k in ks: spans.append((prev,cands[k][0],cands[k][1]-cands[k][0])); prev=cands[k][1]
        spans.append((prev,s1,None))
        return spans,best
    r=(s1-s0-1.5)/W; ri=1.2
    spans=None
    for it in range(3):
        sp_,cost=run(r,ri)
        if sp_ is None: break
        spans=sp_
        d=sum(b-a for a,b,_ in spans[1:]); r=d/W; ri=max(0.4,spans[0][1]-spans[0][0])
    if spans is None: return None
    out=[]
    for i,(a,b,g) in enumerate(spans):
        gin=spans[i-1][2] if i>0 else None
        out.append({'a':round(a,3),'b':round(b,3),'gap_before':gin,'gap_after':g})
    return {'intro':out[0],'verses':out[1:],'thr':thr,'rate':r,'len':T}
