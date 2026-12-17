import json,sys
W,OUT=sys.argv[1],sys.argv[2]
T=json.load(open(f'{W}/text.json')); R=json.load(open(f'{W}/results.json'))
books=[[b['name'],b['single'],b['slug']] for b in T['books']]
chs=[];flag=0;nv=0;nfa=0;nml=0
for bi,b in enumerate(T['books']):
    for ci in range(len(b['chapters'])):
        r=R[f'{bi}:{ci+1}']
        chs.append({'b':bi,'c':ci+1,'v':[[v[0],round(v[1],2),v[2],v[3],[round(x,2) for x in v[4]],v[5]] for v in r['verses']]})
        flag+=r['stats']['flagged']; nv+=r['stats']['n']; nfa+=r['stats'].get('fa',0); nml+=sum(1 for v in r['verses'] if len(v[3])>1)
json.dump({'narrators':{'S':'Souer','H':'Hays','G':'Gilbert'},'books':books,'chapters':chs},open(f'{OUT}/schedule.json','w'),ensure_ascii=False,separators=(',',':'))
print('chapters',len(chs),'verses',nv,'flagged',flag,'multi-line verses',nml,'force-aligned',nfa,'hours %.1f'%(sum(v[1]+0.6 for c in chs for v in c['v'])/3600))
