# forced alignment of a verse clip to its text with pocketsphinx; returns onset time of each piece
import re,numpy as np
from pocketsphinx import Decoder
SR=16000
_dec=None; _dict=None
def dec():
    global _dec,_dict
    if _dec is None:
        _dec=Decoder(samprate=SR,loglevel='FATAL',bestpath=False)
        import pocketsphinx,os
        _dict=set(l.split()[0].split('(')[0] for l in open(os.path.join(pocketsphinx.get_model_path(),'en-us','cmudict-en-us.dict')))
    return _dec
def toks(t): return re.findall(r"[a-z]+(?:'[a-z]+)?",t.lower().replace('’',"'"))
def piece_onsets(x16,pieces):
    d=dec()
    words=[];owner=[]
    for j,p in enumerate(pieces):
        for w in toks(p):
            if w in _dict: words.append(w); owner.append(j)
    if not words: return None
    try:
        d.set_align_text(' '.join(words))
        d.start_utt(); d.process_raw(x16.tobytes(),full_utt=True); d.end_utt()
        segs=[(s.word,s.start_frame/100) for s in d.seg() if s.word not in ('<s>','</s>','<sil>','[NOISE]')]
    except Exception as e:
        return None
    if len(segs)!=len(words): return None
    on=[None]*len(pieces)
    for (w,t),j in zip(segs,owner):
        if on[j] is None: on[j]=t
    return on
