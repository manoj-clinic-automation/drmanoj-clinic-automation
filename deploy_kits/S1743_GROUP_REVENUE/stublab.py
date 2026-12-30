# a stand-in of NK's lab_month in its own shapes (made-up figures but December's, read from the live page)
import types,sqlite3,os,datetime as dt
def make(path,today,ms):
    sqlite3.connect(path).execute("CREATE TABLE IF NOT EXISTS x(a)")
    L=types.ModuleType('lab_month'); L.J=types.SimpleNamespace(LAB_DB=path); L.MINE,L.SELF,L.WAIT="Dr Manoj Kumar Agarwal","Self","Not in Labmate yet"
    L.missing=set(); L.fail=False
    def span(m):
        d=dt.date(int(m[:4]),int(m[5:]),1);o=[]
        while d.isoformat()[:7]==m and d<=today: o.append(d.isoformat()); d+=dt.timedelta(days=1)
        return o
    def days(c,want):
        if L.fail: raise RuntimeError("no lab")
        return dict((d,1) for d in want if d not in L.missing), len(L.missing)
    T=lambda n,ch,di,ca,u,du: dict(bills=n,ch=ch,di=di,net=ch-di,ca=ca,u=u,du=du,dth=0,fee=0,tests=n)
    def whole(c,D,m):
        k=1.0 if m==ms[-1] else 0.6+0.05*(ms.index(m) if m in ms else 0); t=lambda *a: T(int(a[0]*k),*[round(x*k) for x in a[1:]])
        S=[(L.MINE,L.MINE,t(90,190550,60860,65180,59890,4620)),("Dr A","Dr A",t(11,14420,1150,13270,0,0)),("Dr B","Dr B",t(37,32950,1600,13700,5400,13250)),("Other doctors (17)","*other",t(20,16530,3470,5660,4150,3250)),(L.SELF,L.SELF,t(29,35530,16795,13925,1630,1750))]
        A=dict((x,sum(s[2][x] for s in S)) for x in ('bills','ch','di','net','ca','u','du')); A['fee']=0
        ch=round(15613*k); dn,sn,db=round(68460*k),round(17310*k),round(114100*k)
        return dict(m=m,days=[d for d in D if d[:7]==m],src=S,few=list(range(17)),lab=A,lab_net=A['net'],mine=S[0][2],self=S[4][2],chg=dict(cen=ch,staff=0),lab_after=A['net']-ch,dth_net=dn,dth_bills=db,share=.6,sugar=[103,1628],sugar_net=sn,cash=round(115865*k),upi=round(74430*k),net=A['net']-ch+dn+sn)
    L.span,L.days,L.whole=span,days,whole
    L.owed=lambda c:{'2026-27':{'2026-12':{'ayushman':[35,52450,31470.0],'tpa':[8,20300,12180.0]}},'2025-26':{'x':{'ayushman':[46,1,73080.0],'tpa':[0,0,0.0]}}}
    L.fy_of=lambda m:"%d-%02d"%(int(m[:4])-(int(m[5:7])<4),(int(m[:4])-(int(m[5:7])<4)+1)%100)
    return L
