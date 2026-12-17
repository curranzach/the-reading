# check every verse file says its own verse (not a neighbour's), using a small-grammar recognizer
import sys,os,json,subprocess,numpy as np
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import which
ROOT=sys.argv[1]
D=json.load(open(f'{ROOT}/schedule.json'))
def check(ci):
    c=D['chapters'][ci]; slug=D['books'][c['b']][2]; V=c['v']; out=[]
    for i,v in enumerate(V):
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f"{ROOT}/a/{slug}/{c['c']}-{v[0]}.mp3",'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout,np.int16)
        w=which.which(x,[' '.join(V[j][3]) if 0<=j<len(V) else None for j in (i-1,i,i+1)])
        out.append((slug,c['c'],v[0],v[2],{0:'prev',1:'ok',2:'next',None:'unclear'}[w]))
    return out
if __name__=='__main__':
    with Pool(4) as p: res=[r for rs in p.map(check,range(len(D['chapters']))) for r in rs]
    from collections import Counter
    cnt=Counter(r[4] for r in res); print(len(res),'verses',dict(cnt))
    print('says a neighbour:',[r[:4] for r in res if r[4] in ('prev','next')][:40])
