import json,re,sys
t=sys.argv[1]; a=json.load(open('old'+t+'.json'))['O']; b=json.load(open('new'+t+'.json'))['O']
def n(x):
    s=x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,sort_keys=True)
    s=re.sub(r'S1758_AMIR_ONE_JOB|S1797_AMIR_DAY_ONCE|S1785_AMIR_PUNCH_BANNER','KIT',s)
    s=re.sub(r'2027-01-02[ T]06:\d\d:\d\d','<clock>',s); s=s.replace("<a href='/finance/amir/step/6'>his card","<a href='/finance/amir'>his page")
    return s
same=0
for k in sorted(set(a)|set(b)):
    if k in a and k in b and n(a[k])==n(b[k]): same+=1; continue
    if k.startswith('db:'):
        d=[]
        for x in sorted(set(a[k])|set(b[k])):
            p=sorted(n(q) for q in (a[k].get(x) or [0,[]])[1]); q=sorted(n(q) for q in (b[k].get(x) or [0,[]])[1])
            if p!=q: d.append((x,len(p),len(q),[z[:150] for z in p if z not in q][:2],[z[:150] for z in q if z not in p][:2]))
        if not d: same+=1; continue
        print(k,d); continue
    x,y=n(a.get(k,'-')),n(b.get(k,'-')); i=next((i for i,(p,q) in enumerate(zip(x,y)) if p!=q),0); print('DIFF',k,len(x),len(y),'|',x[max(0,i-60):i+120].replace('\n',' '),'|',y[max(0,i-20):i+120].replace('\n',' '))
print(t,'same',same,'of',len(set(a)|set(b)), 'taps', sum(k.startswith('tap') for k in a))
