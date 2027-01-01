import sys,os,json,tempfile,time,subprocess
sys.dont_write_bytecode=True; P=os.path.abspath(sys.argv[1]); sys.path.insert(0,P); ok=n=0
def T(name,f):
    global ok,n; n+=1
    try: v=f()
    except Exception as e: v=False; name+="  [%s: %s]"%(type(e).__name__,str(e)[:120])
    ok+=bool(v); print(("ok    " if v else "FAIL  ")+name)
try: import print_watch as W
except ImportError: print("RESULT 0/17"); sys.exit()
class Fake:
    def __init__(s): s.q=[]; s.d={}; s.closed=[]; s.names=["HP Laser 103","OneNote for Windows 10","Fax"]
    def printers(s): return s.names
    def open(s,p,read_job=False): return p
    def close(s,h): s.closed.append(h)
    def jobs(s,h): return [dict(j) for j in s.q]
    def data(s,p,j):
        x=s.d.get(j)
        if x is None: raise OSError("open: error 5")
        return x
d=tempfile.mkdtemp(); r=os.path.join(d,"marg"); os.mkdir(r); F=Fake(); 
try: w=W.Watch(F,os.path.join(d,"o"),(r,),(os.path.join(r,"ts*.tmp"),))
except TypeError: w=W.Watch(F,os.path.join(d,"o"),(r,))
J=lambda i,st=0,pg=1,sz=10: dict(id=i,doc="BILL",user="user",datatype="NT EMF 1.008",driver="HP",status=st,pages=pg,size=sz)
rows=lambda f="prints.jsonl": [json.loads(x) for x in open(os.path.join(d,"o",f))] if os.path.exists(os.path.join(d,"o",f)) else []
T("only the real printer is watched",lambda: (w.step(),list(w.h)==["HP Laser 103"])[1])
def one(): F.q=[J(1,8,0,3)]; F.d={1:b"abc"}; w.step(); F.d={1:b"abcdef"}; F.q=[J(1,16,1,6)]; w.step(); open(os.path.join(r,"x.txt"),"w").write("hi"); F.q=[]; w.step(); R=rows(); return len(R)==1 and R[0]["bytes"]==6 and R[0]["pages"]==1 and open(os.path.join(d,"o",R[0]["file"]),"rb").read()==b"abcdef" and "x.txt" in R[0]["beside"][0] and R[0]["doc"]=="BILL"
T("a bill: one line, its whole copy, what Marg wrote beside it",one)
def no(): F.q=[J(2)]; w.step(); w.step(); F.q=[]; w.step(); return rows()[-1]["why"]=="open: error 5" and rows()[-1]["file"]==""
T("a copy Windows does not give: said, nothing else",no)
def two(): F.q=[J(3),J(4)]; F.d={3:b"3",4:b"44"}; w.step(); F.q=[J(4)]; w.step(); F.q=[]; w.step(); return [x["job"] for x in rows()[-2:]]==[3,4]
T("two jobs at once",two)
def again(): F.q=[J(3)]; F.d={3:b"new"}; w.step(); F.q=[]; w.step(); return rows()[-1]["bytes"]==3
T("a job number used again is a new job",again)
def tab():
    p=os.path.join(r,"tsc_a.tmp"); q=os.path.join(r,"tsc_old.tmp"); open(p,"wb").write(b"BILL"); open(q,"wb").write(b"OLD"); os.utime(q,(1,1)); F.q=[J(9)]; F.d={}; w.step(); os.remove(p); F.q=[]; w.step(); x=rows()[-1]
    return len(x["tables"])==1 and x["tables"][0].endswith("job9__tsc_a.tmp") and open(os.path.join(d,"o",x["tables"][0]),"rb").read()==b"BILL"
T("Marg's own table of the bill is copied at once, an old one is not",tab)
def lock():
    p=os.path.join(r,"tsc_b.tmp"); os.mkdir(p); F.q=[J(10)]; w.step(); a=json.loads(json.dumps(w.seen[("HP Laser 103",10)])); os.rmdir(p); open(p,"wb").write(b"B2"); w.step(); F.q=[]; w.step(); x=rows()[-1]; os.remove(p)
    return a["not_read"] and a["tables"]=={} and len(x["tables"])==1 and x["not_read"]==[]
T("a table Marg still holds is tried again",lock)
def cap(): W.KEEP=2; w.prune(); return len([x for x in os.listdir(os.path.join(d,"o")) if x.endswith((".spl",".tmp"))])==2
T("only the newest copies are kept",cap)
def gone(): F.names=[]; w.listed=0; w.step(); return F.closed==["HP Laser 103"] and w.h=={}
T("a printer taken away is let go",gone)
def child():
    p=subprocess.Popen([sys.executable,"-B","-c","import sys;sys.path.insert(0,%r);import print_watch as W\nclass X:\n  def printers(s): return []\nW.Win=X;W.OUT=%r;W.Watch.__init__.__defaults__=(%r,(),())\nW.main()"%(P,d+"/c",d+"/c")],stdin=subprocess.PIPE); time.sleep(1.2); a=p.poll() is None; p.stdin.close(); time.sleep(.6); b=p.poll()==0; p.poll() is None and p.kill(); return a and b
T("the process ends when the watcher ends",child)
def newer():
    c=os.path.join(d,"pw.py"); s=open(os.path.join(P,"print_watch.py")).read().replace("w = Watch(Win())","w = type('X',(),dict(step=lambda s:None,write=lambda s,*a:None))()"); open(c,"w").write(s); p=subprocess.Popen([sys.executable,"-B",c],stdin=subprocess.PIPE); time.sleep(1); a=p.poll() is None; os.utime(c,(5,5)); time.sleep(1); b=p.poll()==3; p.poll() is None and p.kill(); return a and b
T("a newer copy of the file: it ends, to be begun again",newer)
def layout():
    D2=os.path.join(d,"form"); os.mkdir(D2); [open(os.path.join(D2,"mg."+e),"wb").write(b"F") for e in ("frx","frt")]; F.names=["HP Laser 103"]; w.listed=0; W.WIDE_ROOTS=(r,); W.time.sleep,z=(lambda s:None),W.time.sleep
    open(os.path.join(r,"new_thing.dat"),"w").write("x"); F.q=[dict(J(20),doc=os.path.join(D2,"mg.frx"))]; w.step(); z(.5); F.q=[]; w.step(); W.time.sleep=z
    o=os.path.join(d,"o"); X=rows("wide.jsonl"); return os.path.exists(o+"/form__mg.frx") and os.path.exists(o+"/form__mg.frt") and len(X)==1 and any("new_thing.dat" in y for y in X[0]["changed"])
T("the bill's layout is kept once; what else changed is named",layout)
def few(): 
    W.WIDE_N=1; F.q=[dict(J(21),doc=os.path.join(d,"form","mg.frx"))]; w.step(); time.sleep(.4); F.q=[]; w.step(); return len(rows("wide.jsonl"))==1
T("the wide look stops after its few prints",few)
def shot():
    import zlib,struct
    b=W.png(2,2,bytes([1,2,3,0, 4,5,6,0, 7,8,9,0, 10,11,12,0])); i=b.index(b"IDAT"); raw=zlib.decompress(b[i+4:i+4+struct.unpack(">I",b[i-4:i])[0]])
    if raw!=bytes([0,3,2,1,6,5,4, 0,9,8,7,12,11,10]): return False
    time.sleep(3); W.marg_picture=lambda:(2,2,bytes(16)); W.SHOT_N=1; z=W.time.sleep; import shutil; shutil.rmtree(os.path.join(d,"o","shots"),ignore_errors=True)
    for k in (30,31): F.q=[dict(J(k),doc=os.path.join(d,"form","mg.frx"))]; w.step(); z(2.6); F.q=[]; w.step(); z(1)
    S=sorted(os.listdir(os.path.join(d,"o","shots"))); open(os.path.join(d,"o","shots","old__x.tail"),"w").write("x")
    return len(S)==2 and all("job30" in x and x.endswith(".png") for x in S)
T("Marg's window at the print: a true picture, of the first bills only",shot)
def scr():
    import types
    class U:
        front=5
        def GetWindowThreadProcessId(s,h,p): p._obj.value={7:70,8:70,5:50}[h if isinstance(h,int) else h.value]
        def GetForegroundWindow(s): return s.front
        def GetWindowRect(s,h,p): p._obj.left,p._obj.top=-8,3; return 1
        def GetDC(s,h): return 99
        def ReleaseDC(s,h,c): L.append(("rel",c.value))
    class G:
        ok=1
        def BitBlt(s,*a): L.append([x.value if hasattr(x,"value") else x for x in a]); return s.ok
    import ctypes as C
    L=[]; u,g=U(),G(); h=C.c_void_p(7)
    try: W.off_screen(u,g,h,C.c_void_p(1),800,600); return False                                                  # another program is in front: no picture
    except OSError as e: a="not in front" in str(e) and L==[]
    u.front=8; W.off_screen(u,g,h,C.c_void_p(1),800,600); b=L==[[1,0,0,800,600,99,-8,3,0x00CC0020],("rel",99)]   # a box of Marg's in front: its place on the screen
    g.ok=0
    try: W.off_screen(u,g,h,C.c_void_p(1),800,600); return False
    except OSError: return a and b and L[-1]==("rel",99)
T("Windows refuses the window's own picture: its place off the screen, only while Marg is in front",scr)
def every():
    for x in ("sln1_z.tmp","tdisp.tmp","rep.pdf"): open(os.path.join(r,x),"wb").write(b"Q")
    w.tables=(os.path.join(r,"*"),); F.q=[J(22)]; w.step(); F.q=[]; w.step(); t=" ".join(rows()[-1]["tables"]); return "sln1_z" in t and "tdisp" in t and "rep.pdf" not in t
T("every small file of Marg's is copied, never a report",every)
def spawn():
    import marg_watch as M; o=[]; M.HERE=d; M.start_print_watch(o.append); time.sleep(.5); a=o==[]          # the file is not there: nothing said, nothing broken
    open(os.path.join(d,"print_watch.py"),"w").write("import sys;sys.stdin.read()"); M.start_print_watch(o.append); time.sleep(1); return a and "printer watch: on" in o[0]
T("the watcher starts it, and without the file is as before",spawn)
print("RESULT %d/%d"%(ok,n)); sys.stdout.flush(); os._exit(0)
