"""A made-up console.db + inbox.db + finance.db + ring store of LIVE SHAPE. Numbers 500000xxxx only."""
import sys, os, sqlite3, random, datetime as dt, importlib.util, hashlib, json
sys.dont_write_bytecode=True
B=os.environ.get("S1400_WA_DIR","/root/wa")
IST=dt.timezone(dt.timedelta(hours=5,minutes=30))
NOW=dt.datetime(2026,12,16,11,30,0)
def ph(n): return "5%09d"%n
def make(root, days=150, perday=70, npat=6000, index=False, recs=True, seed=7):
    R=random.Random(seed)
    sys.path.insert(0,B); import portal_console as PC
    p=os.path.join(root,"console.db"); c=sqlite3.connect(p); c.executescript(PC.SCHEMA)
    c.execute("CREATE TABLE call_agent (join_key TEXT PRIMARY KEY, agent TEXT, department TEXT, matched_how TEXT)")
    c.execute("CREATE TABLE fu_all (key TEXT, section TEXT, name TEXT, phone10 TEXT, dx TEXT, due_date TEXT, status_raw TEXT)")
    for i in range(npat):
        c.execute("INSERT INTO patients VALUES (?,?,?,?,?,?,?,?)",(ph(i),"Made Up %d"%i,R.choice(["Knee pain","Back pain","Wrist",""]),str(R.randint(20,80)),R.choice("MF"),"2026-11-%02d"%R.randint(1,28),"",str(1000+i)))
    for k in range(days,-1,-1):
        d=(NOW-dt.timedelta(days=k)).replace(hour=8,minute=0,second=0)
        for j in range(perday):
            t=d+dt.timedelta(seconds=R.randint(0,12*3600))
            if t>NOW: continue
            n=R.choice([R.randint(0,npat-1),R.randint(0,400),npat+R.randint(0,4000)]); inc=R.random()<.6; ans=R.random()<.6
            du=R.randint(5,300); u=int(t.replace(tzinfo=IST).timestamp())-du
            jk="%s_%d"%(ph(n),u) if ans else None
            fn="rec%d_%d.mp3"%(k,j) if ans else ""
            c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (("IN-%d%d"%(k,j)) if inc else "%s_%d"%(ph(n),j),"u%d_%d"%(k,j),"s%d_%d"%(k,j),"incoming" if inc else "obd","bridged" if ans else "missed","In" if inc else "Out",int(ans),str(du),str(max(0,du-12)),str(R.randint(3,25)),fn,t.strftime("%Y-%m-%dT%H:%M:%S+05:30"),ph(n) if inc else "",jk))
            if ans:
                if recs: c.execute("INSERT INTO recordings VALUES (?,?,?,?)",(fn,jk,"https://x.example/%d_%d"%(k,j) if R.random()<.95 else "","f%d_%d"%(k,j)))
                c.execute("INSERT INTO transcripts VALUES (?,?,?,?)",(jk,"","made-up words "*R.randint(0,60),""))
                c.execute("INSERT OR REPLACE INTO call_agent VALUES (?,?,?,?)",(jk,R.choice(["Shivani","Alisha","Reception","Manoj"]),"d","exact"))
                for _ in range(1 if R.random()<.95 else 2):
                    c.execute("INSERT INTO verdicts (join_key,date,agent,patient_name,clinic_id,claimed_outcome,ai_outcome,verdict,ai_reason,evidence,flag_urgent,flag_clinical) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                      (jk,t.strftime("%Y-%m-%d"),"Shivani","" if n>=npat else "Made Up %d"%n,"" if n>=npat else str(1000+n),R.choice(["coming","appointment_booked","","no_action"]),R.choice(["coming","booked","enquiry_only","unclear"]),R.choice(["Match","Mismatch",""]),"why "*8,"ev "*8,R.choice(["","","TRUE"]),""))
    for i in range(900):
        due=(NOW-dt.timedelta(days=R.randint(0,55))).strftime("%Y-%m-%d"); n=R.randint(0,npat-1)
        c.execute("INSERT INTO fu_all VALUES (?,?,?,?,?,?,?)",("k%d"%i,"s","Made Up %d"%n,ph(n),"Knee",due,R.choice(["","Pending","not_coming"])))
    for k,v in (("built_at",NOW.strftime("%Y-%m-%dT11:24:00")),("fu_all",json.dumps({"found":True})),("row_counts","{}")): c.execute("INSERT INTO meta VALUES (?,?)",(k,v))
    if index: c.execute("CREATE INDEX ix_rec_jk ON recordings(join_key)")
    c.commit(); c.close()
    ib=os.path.join(root,"inbox.db"); c=sqlite3.connect(ib); c.execute("CREATE TABLE msgs (rid INTEGER PRIMARY KEY, mid TEXT, phone TEXT, dir TEXT, ts TEXT, mtype TEXT, body TEXT, status TEXT, sent_by TEXT, src TEXT)")
    for k in range(60,-1,-1):
        d=(NOW-dt.timedelta(days=k)).replace(hour=8,minute=0)
        for j in range(90):
            t=d+dt.timedelta(seconds=R.randint(0,12*3600))
            if t<=NOW: c.execute("INSERT INTO msgs (mid,phone,dir,ts,mtype,body,status,sent_by,src) VALUES (?,?,?,?,?,?,?,?,?)",("m%d_%d"%(k,j),"91"+ph(R.randint(0,npat+500)),R.choice(["in","out"]),t.strftime("%Y-%m-%d %H:%M:%S"),R.choice(["text","text","image","template"]),R.choice(["ok","when is the doctor there","thank you"]),R.choice(["sent","delivered","failed"]),"shivani","x"))
    c.commit(); c.close()
    fd=os.path.join(root,"finance.db"); c=sqlite3.connect(fd)
    c.execute("CREATE TABLE patient_visit (visit_date TEXT, clinic_id TEXT, mobile_fp TEXT)"); c.execute("CREATE TABLE dx_visit (clinic_id TEXT, visit_date TEXT, follow_up_date TEXT)"); c.execute("CREATE TABLE clinic_off_day (day TEXT)")
    for i in range(9000):
        n=R.randint(0,npat-1); v=NOW-dt.timedelta(days=R.randint(0,150))
        c.execute("INSERT INTO patient_visit VALUES (?,?,?)",(v.strftime("%Y-%m-%d"),str(1000+n),hashlib.sha256(("salt|%s"%ph(n)).encode()).hexdigest()[:32]))
        c.execute("INSERT INTO dx_visit VALUES (?,?,?)",(str(1000+n),v.strftime("%Y-%m-%d"),(v+dt.timedelta(days=R.randint(5,30))).strftime("%Y-%m-%d")))
    c.commit(); c.close()
    rp=os.path.join(root,"ring.db")
    return p,ib,fd,rp
