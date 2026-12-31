import sys,os,json,tempfile
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.abspath(sys.argv[1])); 
try: import anydesk_log as L
except ImportError: print("RESULT 0/12"); sys.exit()
d=tempfile.mkdtemp(); b=os.path.join(d,"AnyDesk"); os.mkdir(b); o=os.path.join(d,"out"); ok=n=0
def T(name,v):
    global ok,n; n+=1; ok+=bool(v); print(("ok    " if v else "FAIL  ")+name)
def w(f,t,enc="utf-8",m="ab"): open(os.path.join(b,f),m).write(t.encode(enc))
P=[1]; go=lambda: L.once([b],o,lambda:P[0]); rows=lambda: [json.loads(x) for x in open(o+"/lines.jsonl")]
T("no AnyDesk record: nothing kept but the program count", go()==1 and "no AnyDesk record" in open(o+"/where.txt").read())
w("connection_trace.txt","Incoming\t2026-12-30, 03:10\tUser\t111222333\t111222333\r\n","utf-16")
w("ad.trace","   info 2026-12-30 03:10:01.000       back   11 12   app.backend_session - Incoming session request: AMIR (111222333)\n   info 2026-12-30 03:10:02.000  gui 1 2 app.clipboard - text offers\n   info x app.backend_session - Sending input (11) permissions\n   info half line")
T("the history is read: one connection, one session line; clipboard and permissions are not", go()==2)
T("history carries no 'seen' time", all(r["seen"]=="" for r in rows() if r["src"]!="proc"))
T("read again: nothing twice", go()==0)
w("ad.trace"," goes on app.session - Session closed by remote\n")
T("the half line is read when it is whole, with its time seen", go()==1 and rows()[-1]["seen"] and "half line goes on" in rows()[-1]["text"])
w("connection_trace.txt","Incoming\t2026-12-31, 04:00\tPasswd\t9\t9\r\n","utf-16-le"); T("the next connection: one new line, UTF-16", go()==1 and "2026-12-31, 04:00" in rows()[-1]["text"])
w("ad.trace","info app.session - Session started\n",m="wb"); T("AnyDesk began its file again: read from the top", go()==1)
P[0]=2; T("one more AnyDesk program: said once", go()==1 and go()==0)
sent=[]; N=len(rows())
T("a server that does not take them: nothing leaves", L.send(o,lambda:(200,{"ok":True}),lambda x:sent.append(x))==0 and not sent)
T("a refusal: they wait", L.send(o,lambda:(200,{"anydesk":1}),lambda x:(500,{}))==0)
def post(x): sent.append(x); return 200,{"status":"NOTED"}
T("taken: all, in order, once", L.send(o,lambda:(200,{"anydesk":1}),post)==N and L.send(o,lambda:(200,{"anydesk":1}),post)==0 and [r["n"] for r in sent[0]["lines"]]==list(range(1,N+1)))
L.KEEP_BYTES=10; w("ad.trace","info app.session - Session stopped\n"); go(); T("the kept file is begun again and nothing is lost", L.send(o,lambda:(200,{"anydesk":1}),post)==1)
print("RESULT %d/%d"%(ok,n))
