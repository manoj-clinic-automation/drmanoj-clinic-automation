import sys,os,json,re,hashlib,sqlite3,time
R=sys.argv[1]; out=sys.argv[2]; V=sys.argv[3] if len(sys.argv)>3 else ''; TODAY=os.environ.get('TD') or ('2026-12-27' if V else '2027-01-02'); os.chdir(R); sys.path.insert(0,R); sys.path.insert(0,R+'/spine')
os.environ['SPINE_DB']=R+'/spine/spine.db'; os.environ['FINANCE_DB']=R+'/finance.db'; os.environ['DUTY_MAP_JSON']=os.path.expanduser('~/mnt/dr-manoj-git/drmanoj-clinic-automation/claude_code_briefs/DUTY_MAP.json')
import datetime as D
import amir_day as AD, amir_page, amir_visit
from flask import Flask,g
DB=R+'/finance.db'; USER={'u':'manoj'}; CLOCK={'t':None}
real_now=AD._now
def fake():
    return CLOCK['t'] or real_now()
AD._now=fake
app=Flask('x')
def db():
    if 'cx' not in g:
        g.cx=sqlite3.connect(DB); g.cx.row_factory=sqlite3.Row
    return g.cx
@app.teardown_appcontext
def bye(e):
    c=g.pop('cx',None)
    if c: c.close()
def req(*roles,unit=None):
    u=dict(user=USER['u'],username=USER['u'],roles=['checker'] if USER['u']=='manoj' else ['viewer'])
    if roles==('checker',) and USER['u']!='manoj': return None,('no',403)
    return u,None
AD.init(app,db,req,unit='medical')
if os.environ.get('FX'):
    import scan_register as SR
    x=sqlite3.connect(DB); B=x.execute("SELECT id,supplier_norm,bill_no,bill_date,COALESCE(bw_amount_p,amount_p),scan_bill_id FROM purchase_bill WHERE scan_bill_id IS NOT NULL AND bill_date>='2026-12-15' ORDER BY id DESC LIMIT 6").fetchall(); x.close()
    EX=[dict(kind='dealer',paper='DEEPAM PHARMA'),dict(kind='date',paper='2027-01-01'),dict(kind='number',paper_no='X-77'),dict(kind='double',numbers=['A1','A2']),dict(kind='less',items=[dict(name='ALPHA',qty='2')]),dict(kind='roundoff',items=[])]
    def fx(cx,fast=False):
        return [dict(dict(bill_id=b[0],month=b[3][:7],supplier=b[1],bill_no=b[2],date=b[3],scan=b[5],stamp='B-1',marg_p=b[4],paper_p=b[4]+(100 if e['kind']=='roundoff' else 5000),diff_p=5000,items=[],numbers=[b[2]]),**e) for b,e in zip(B,EX)]
    SR.s738_fixes=fx
c=app.test_client(); O={}; T={}
def norm(t):
    t=re.sub(r'\b[6-9]\d{9}\b','<m>',t); t=re.sub(r'"generated_at": ?"[^"]*"','',t); return t
def get(k,u,**kw):
    t0=time.time(); r=(c.post if kw.pop('post',0) else c.get)(u,**kw); T[k]=round(time.time()-t0,2)
    O[k]='%d %s %s'%(r.status_code,r.headers.get('Location',''),norm(r.get_data(as_text=True)))
def dump(k):
    x=sqlite3.connect(DB); h={}
    for (t,) in x.execute("select name from sqlite_master where type='table'").fetchall():
        if t.startswith(('amir','s738','s740','s1256','stock_stage','purchase_audit','setting','scan_','supplier_msg','bws')):
            rows=[repr(tuple(r)) for r in x.execute('select * from "%s"'%t)]
            h[t]=[len(rows),sorted(rows)]
    O['db:'+k]=h; x.close()
def at(s): CLOCK['t']=D.datetime.strptime(s,'%Y-%m-%d %H:%M').replace(tzinfo=AD.IST)
if V:
    x=sqlite3.connect(DB)
    J=[('T1:ask','ask','PATOPAN DSR','Bill mein 5 kyon?','fixed,right,unknown'),('S971:clm:1:x','ask','MEG QCS','MEG QCS voucher','made,already'),('S973:prt:12:AB12','ask','MEG QCS','print chahiye','printed'),
       ('cat:X','category','LINVIZ 600',None,None),('vbill:KEDAR X','vendor_bill','KEDAR X',None,None),('tap:Z','tap','ZIBO','STOCK ISSUE banaiye: 4 patte','sub'),('S971:rev:ISSUE:55:20261220:1','tap','NEXPAR','ulta kijiye: 3 patte',None)]
    for k in J: x.execute("INSERT INTO amir_job (key,kind,subject,text_hi,sub_hi,created_at,show_from) VALUES (?,?,?,?,?,'2026-12-20 08:00:00','2026-12-20 08:00:00')",k)
    b=x.execute("SELECT id,supplier_norm,bill_no,bill_date,bw_amount_p,bw_md5 FROM purchase_bill WHERE bw_md5 IS NOT NULL AND bill_date>='2026-12-01' ORDER BY id DESC LIMIT 3").fetchall()
    for n,q in enumerate(b[:2]):
        x.execute("INSERT INTO amir_bill_answer (bill_id,supplier_norm,bill_no,bill_date,day,reason,by_user,at) VALUES (?,?,?,?, '2026-12-20','self','amir','2026-12-20 09:00:00')",q[:4])
        x.execute("INSERT INTO amir_self_wait (supplier_norm,bill_no,bill_date,marked_at,marked_by,marg_p,paper_p,export_md5,export_at,bill_id) VALUES (?,?,?,'2026-12-20 09:00:00','amir',?,?, 'zz','2026-12-01 09:00:00',?)",(q[1],q[2],q[3],q[4]+500,q[4] if n==0 else None,q[0]))
    m=x.execute("SELECT id,amount_p FROM purchase_bill WHERE scan_bill_id IS NOT NULL AND bill_date>='2026-12-10' ORDER BY id LIMIT 4").fetchall()
    for n,(i,a) in enumerate(m): x.execute("UPDATE purchase_bill SET amount_p=amount_p+?, bw_amount_p=bw_amount_p+?, sw_amount_p=sw_amount_p+? WHERE id=?" if 'sw_amount_p' in [r[1] for r in x.execute('pragma table_info(purchase_bill)')] else "UPDATE purchase_bill SET amount_p=amount_p+?, bw_amount_p=bw_amount_p+? WHERE id=?",((7300 if n%2 else -5100),)*(3 if 'sw_amount_p' in [r[1] for r in x.execute('pragma table_info(purchase_bill)')] else 2)+(i,))
    x.commit(); x.close()
at(TODAY+' 08:40')
for n in range(14): get('look%d'%n,'/finance/amir?n=%d'%n)
for d in (TODAY,'2027-01-01','2026-12-31','2026-12-30','2026-12-23','2026-12-22','2026-12-21','2026-12-16','2026-11-30'):
    get('day '+d,'/finance/amir/day?d='+d); get('sum '+d,'/finance/amir/day/api/visit-summary?date='+d); get('visit '+d,'/finance/amir/visit?d='+d)
get('health','/finance/amir/api/healthz')
with app.app_context():
    t0=time.time(); O['needs']=AD.needs_you_lines(db()); T['needs']=round(time.time()-t0,2)
    S=AD.state(db(),TODAY,'amir',owner=True)
    O['open_items']=amir_visit.open_items(db(),TODAY,S)
    O['build']={k:v for k,v in amir_visit.build(db(),TODAY if V else '2027-01-01').items() if k!='made_at'}
dump('after reads')
USER['u']='amir'
get('amir first','/finance/amir'); get('bws_line','/finance/amir/api/bws_line'); get('step6','/finance/amir/step/6'); get('sum no','/finance/amir/day/api/visit-summary')
get('punch','/finance/amir/job',post=1,data={'key':'punch','v':'remote'})
def key():
    m=re.search(r"name=key value='([^']*)'",O[K]); vs=re.findall(r"name=v value='([^']*)'",O[K]); return (m and m.group(1)),vs
import html as H
i=0; K='p0'; get(K,'/finance/amir')
seen=[]
for i in range(1,60 if V=='b' else 30):
    k,vs=key(); seen.append((k,vs))
    if not k: break
    v='done' if 'done' in vs else (vs[0] if vs else 'done')
    if V=='b' and vs: v=vs[-1]
    if i in (5,9) or (V=='b' and [x[0] for x in seen].count(k)>1): v='later'
    CLOCK['t']+=D.timedelta(minutes=1)
    get('tap%d'%i,'/finance/amir/job',post=1,data={'key':H.unescape(k),'v':v})
    K='p%d'%i; get(K,'/finance/amir')
O['seen']=seen
dump('after his visit')
if V:
    with app.app_context():
        cx=db(); J={r[1]:r[0] for r in cx.execute("select id,key from amir_job")}; res=[]
        for v,n in ((('ask:%d:fixed'%J['T1:ask']),'ek | do'),(('ask:%d:fixed'%J['T1:ask']),''),(('ask:%d:already'%J['S971:clm:1:x']),''),(('ask:%d:printed'%J['S973:prt:12:AB12']),''),(('ask:%d:vdump'%J['T1:ask']),''),
                    ('cat',''),('cat',''),('scan:%d'%J['vbill:KEDAR X'],''),('nf:%d'%J['vbill:KEDAR X'],''),('tap:%d'%J['tap:Z'],''),('tap:%d'%J['tap:Z'],''),('tap:99999',''),('junk',''),('s1256reg:712,713,x',''),('',''),(None,'')):
            r=AD._s494_tap(cx,'amir',v,n); res.append((str(v)[:4],r if not str(v).startswith('s1256') else 'reg'))
        O['taps']=res; AD.settle(cx,AD.state(cx,TODAY,'amir'))
    dump('after taps')
USER['u']='manoj'
for d in (TODAY,): get('day2 '+d,'/finance/amir/day?d='+d); get('sum2 '+d,'/finance/amir/day/api/visit-summary?date='+d); get('visit2 '+d,'/finance/amir/visit?d='+d)
get('badmark','/finance/amir/bws/act',post=1,data={'mark_id':'999999','action':'marg_right'})
json.dump(dict(O=O,T=T),open(out,'w'),ensure_ascii=False,default=str)
print(len(O),'things',{k:T[k] for k in ('look0','day 2027-01-01','needs','amir first')}, [s[0] for s in seen])
