# which of a few candidate texts does this clip say? small-grammar decode with pocketsphinx
import re,os,numpy as np,pocketsphinx
from pocketsphinx import Decoder
_d=None;_dict=None
def _init():
    global _d,_dict
    if _d is None:
        _d=Decoder(samprate=16000,loglevel='FATAL')
        _dict=set(l.split()[0].split('(')[0] for l in open(os.path.join(pocketsphinx.get_model_path(),'en-us','cmudict-en-us.dict')))
def toks(t): return [w for w in re.findall(r"[a-z]+(?:'[a-z]+)?",t.lower().replace('’',"'")) if w in _dict]
def which(x16,texts):
    """x16: int16 mono 16k. texts: list of strings (None to skip). returns index of best match or None"""
    _init()
    alts=[(i,' '.join(toks(t))) for i,t in enumerate(texts) if t]
    alts=[(i,a) for i,a in alts if a]
    if len(alts)<2: return None
    g='#JSGF V1.0;\ngrammar v;\npublic <s> = '+' | '.join(f'( {a} )' for _,a in alts)+' ;\n'
    try:
        _d.set_jsgf_string('v',g); _d.activate_search('v')
        _d.start_utt(); _d.process_raw(x16.tobytes(),full_utt=True); _d.end_utt()
        h=_d.hyp()
    except Exception: return None
    if not h: return None
    hw=h.hypstr.split()
    best=None;bs=-1
    for i,a in alts:
        aw=a.split(); s=len(set(hw)&set(aw))/max(len(set(aw)),1)-abs(len(hw)-len(aw))/max(len(aw),1)*0.5
        if s>bs: bs=s;best=i
    return best
