#!/usr/bin/env python3
"""walk_s1426.py <old dir> <new dir> <live portal dir> <wa dir> -- old / new hold calls_console.py, calls_staff.py, processor.py, reception_home.py. Made-up
patients (numbers 5xxxxxxxxx that belong to nobody), a frozen clock, no live store. 'RESULT S1426 n/16'."""
import datetime as dt, hashlib, importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1405 as W
TPY = os.environ.get("TPY") or sys.executable                      # the tracker's own Python (3.11): the portal's is older and cannot open the engine

def fp(p): return hashlib.sha256(("salt|%s" % p).encode()).hexdigest()[:32]

# (mobile's end, name in the follow-up list, section, days late)
FU = [(9001, "Ram Made", "Actionable Missed Follow-Up", 6), (9001, "Sita Made", "Grace Period", 2),            # a family: two waiting
      (9002, "Mohan Walk", "Actionable Missed Follow-Up", 8),                                                  # his wife came, not he
      (9003, "Arif", "Actionable Missed Follow-Up", 9), (9003, "Mohd Arif Khan", "Actionable Missed Follow-Up", 5),   # one man, two spellings
      (9004, "Raju Walk", "Grace Period", 3), (9004, "Meena Walk", "Grace Period", 3),                         # 'not coming' filed for him alone
      (9005, "Reached Walk", "Grace Period", 3), (9006, "Came Walk", "Actionable Missed Follow-Up", 7),
      (9007, "June Walk", "Expired Unresolved", 175), (9008, "Newest Walk", "Probable Dropout", 15), (9008, "Newest Walk", "Probable Dropout", 40)]
REF = [("9701", "Ram Made", 9001), ("9702", "Sita Made", 9001), ("9703", "Mohan Walk", 9002), ("9704", "Geeta Walk", 9002), ("9709", "Arif Khan", 9003),
       ("9705", "Raju Walk", 9004), ("9706", "Meena Walk", 9004), ("9707", "Reached Walk", 9005), ("9708", "Came Walk", 9006), ("9710", "Rani Walk", 9006)]

def build(T, ref=True):
    import fixture_s1400 as fx
    W.build(T); t = fx.NOW; day = lambda a: (t.date() - dt.timedelta(days=a)).isoformat(); c = sqlite3.connect(T + "/console.db")
    c.execute("UPDATE fu_all SET section='Expired Unresolved' WHERE due_date < ?", (day(30),))       # as the tracker does it: by the days alone
    for i, (n, nm, sec, a) in enumerate(FU): c.execute("INSERT INTO fu_all VALUES (?,?,?,?,?,?,'')", ("z%d" % i, sec, nm, "5%09d" % n, "Hip", day(a)))
    for cid, nm, n in REF:                                           # the console knows ONE patient a number: the first
        if not c.execute("SELECT 1 FROM patients WHERE phone10=?", ("5%09d" % n,)).fetchone(): c.execute("INSERT INTO patients VALUES (?,?,?,?,?,?,?,?)", ("5%09d" % n, nm, "Neck", "40", "M", "2026-11-01", "", cid))
    for n, a, cl, cid in ((9004, 2, "k_not_coming", "9705"), (9005, 1, "k_coming", "9707")):
        p = "5%09d" % n; e = "%sT12:00:00+05:30" % day(a); jk = "%s_%d" % (p, int(dt.datetime.fromisoformat(e).timestamp()) - 60)
        c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,'obd','bridged','Out',1,'60','45','9','',?,?,?)", (p + "_z", "z" + p, "sz" + p, e, p, jk))
        c.execute("INSERT INTO verdicts (join_key,date,agent,patient_name,clinic_id,claimed_outcome,ai_outcome,verdict) VALUES (?,?,'Shivani','',?,?,'coming','Match')", (jk, day(a), cid, cl))
    c.commit(); c.close(); f = sqlite3.connect(T + "/finance.db")
    for cid, n, a in (("9704", 9002, 1), ("9708", 9006, 1)): f.execute("INSERT INTO patient_visit (visit_date,clinic_id,mobile_fp) VALUES (?,?,?)", (day(a), cid, fp("5%09d" % n)))
    if ref:
        f.execute("CREATE TABLE patient_ref (clinic_id,name,mobile,last_seen,merged_into)")
        f.executemany("INSERT INTO patient_ref VALUES (?,?,?,'2026-11-01',NULL)", [(c_, nm, "5%09d" % n) for c_, nm, n in REF])
    f.commit(); f.close()

def dump(code, root, out):
    """The owner's list and page, and the W pages of the four phone logins."""
    W.dump(code, root, out); r = json.load(open(out)); import calls_console as cc, calls_staff as S, fixture_s1400 as fx
    con = cc._H["console_conn"](); fu = cc.followup_list(con, fx.NOW, fin_db=root + "/finance.db", inbox_path=root + "/inbox.db")
    keep = ("name", "phone", "cid", "dx", "due", "age", "tone", "pill", "closed", "also", "called", "reached", "reached_before", "line_today", "reached_today", "section")
    r["fu"] = {b[0]: [{k: x.get(k) for k in keep} for x in b[3]] for b in fu["bands"]}; r["came"] = [{k: x.get(k) for k in keep} for x in fu["came"]]; r["n"] = [fu["open"], fu["today"], {k: v for k, v in fu["fl"].items()}]
    r["line"] = S.follow_line(con, fx.NOW, inbox_path=root + "/inbox.db", fin_db=root + "/finance.db"); r["code"] = cc.__file__
    json.dump(r, open(out, "w"))

def run(por, d0, root, wa, sub=()):
    """sub: (file, text) pairs written over the copies -- the controls"""
    d = tempfile.mkdtemp(prefix="code_", dir=root); out = root + "/o26.json"
    for f in os.listdir(por):
        if f.endswith(".py") and not os.path.isdir(por + "/" + f): shutil.copy(por + "/" + f, d)
    for f in ("calls_console.py", "calls_staff.py"): shutil.copy(d0 + "/" + f, d)
    for f, t in sub: open(d + "/" + f, "w", encoding="utf-8").write(t)
    if os.path.exists(out): os.remove(out)
    e = dict(os.environ, RING_PORTAL_DIR=root, FINANCE_DB=root + "/finance.db", FINANCE_DIR=root, S1400_WA_DIR=wa, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", d, root, out], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(p.stdout.decode()[-600:])
    return json.load(open(out))

def clears(path, T):
    """The engine's own sync_reinstatements on made-up rows -> {follow-up: (status, reason)}"""
    d = tempfile.mkdtemp(prefix="pr_", dir=T); shutil.copy(path, d + "/processor.py")
    for m in ("diagnosis_normalizer", "concessions", "revenue", "revenue_ingest"): open(d + "/%s.py" % m, "w").write("")
    code = ("import sys,json;sys.path.insert(0,sys.argv[1]);import pandas as pd,processor as P,datetime as dt\nP.DATA_DIR.mkdir(exist_ok=True)\n"
            "R=lambda f,n:dict({c:'' for c in P.REINSTATE_COLS},Reinstate_ID='R%d'%n,Followup_ID=f,Orig_Call_Date='2026-06-20',Status='Open')\n"
            "P.save_reinstatements(pd.DataFrame([R('F1',1),R('F2',2),R('F3',3),R('F4',4)]))\n"
            "fu=pd.DataFrame([dict(Followup_ID=a,Followup_Status=b) for a,b in (('F1','Expired Unresolved'),('F2','Probable Dropout'),('F3','Returned Late'),('F4','Grace Period'))])\n"
            "P.reconcile_calls=lambda *a,**k:{'rows':[]}\nx=P.sync_reinstatements(pd.DataFrame(),fu,pd.DataFrame(),pd.DataFrame(),dt.date(2026,12,16))\n"
            "print(json.dumps([x,{r.Followup_ID:[r.Status,str(r.Cleared_Reason)] for r in P.load_reinstatements().itertuples()}]))")
    p = subprocess.run([TPY, "-W", "ignore", "-B", "-c", code, d], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode: raise RuntimeError(p.stderr.decode()[-400:])
    return json.loads(p.stdout.decode().strip().splitlines()[-1])

def walk(old, new, por, wa):
    R = []; T = tempfile.mkdtemp(prefix="s1426w_"); T2 = tempfile.mkdtemp(prefix="s1426x_"); os.environ["S1400_WA_DIR"] = wa
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:500]))
    try:
        build(T); a, b = run(por, old, T, wa), run(por, new, T, wa); BK = ("today", "grace", "overdue", "lapsed")
        flat = lambda r: [dict(x, band=k) for k in BK for x in r["fu"][k]]; A, B = flat(a), flat(b); nm = lambda r: {x["name"]: x for x in r}; N, M = nm(B), nm(A)
        dues = lambda r, k: [x["due"] for x in r["fu"][k]]
        ok("01 his page: the latest due date on top, the older below, in every section (%s); the old file began with the oldest" % " ".join("%s %d" % (k, len(b["fu"][k])) for k in BK),
           all(dues(b, k) == sorted(dues(b, k), reverse=True) and len(dues(b, k)) > 5 for k in BK) and dues(a, "lapsed") != sorted(dues(a, "lapsed"), reverse=True), [dues(b, k)[:5] for k in BK])
        h = b["owner"]; same_day = {}
        for x in b["fu"]["overdue"]: same_day.setdefault(x["due"], []).append({"rose": 0, "amber": 1, "green": 2}.get(x["tone"], 3))
        ok("02 within one day: not called first, then not reached, then reached", all(v == sorted(v) for v in same_day.values()) and any(len(set(v)) > 1 for v in same_day.values()))
        special = {f[1] for f in FU}; kn = lambda x: (x["name"], x["phone"]); P, O = {kn(x): x for x in B}, {kn(x): x for x in A}; two = {x["phone"] for x in B if x["also"]}; exp = {kn(x) for x in A if x["section"] == "Expired Unresolved"}; sh = lambda x: {k: v for k, v in x.items() if k != "also"}
        ok("03 everybody else: the same patients, every word of every row as before", {n for n in P if n[0] not in special and n[1] not in two} == {n for n in O if n[0] not in special and n[1] not in two} - exp and all(sh(P[n]) == sh(O[n]) for n in P if n[0] not in special and n[1] not in two) and len(two) < 6 and len(B) > 150, len(B))
        ok("04 a family on one number: both listed, each with his own clinic ID, each naming the other; the old file showed one", "Ram Made" in N and "Sita Made" in N and "Ram Made" not in M and N["Ram Made"]["cid"] == "9701" and N["Sita Made"]["cid"] == "9702"
           and N["Ram Made"]["also"].startswith("Sita Made, due") and N["Sita Made"]["also"].startswith("Ram Made, due"), (N.get("Ram Made"), N.get("Sita Made")))
        ok("05 another of the family came: he stays on the list (the old file took him off); he himself came: off", "Mohan Walk" in N and "Mohan Walk" not in M and "Came Walk" not in N and "Came Walk" in {x["name"] for x in b["came"]})
        ok("06 one man in two spellings is one row, the latest date", "Mohd Arif Khan" in N and "Arif" not in N and [x["due"] for x in B if x["phone"] == "5000009008"] == ["2026-12-01"], [x["name"] for x in B if x["phone"] == "5000009003"])
        ok("07 'not coming' filed for one of two closes him alone", "Meena Walk" in N and "Raju Walk" not in N and {x["name"]: x["closed"] for x in b["came"]}.get("Raju Walk") == "notcoming", [x["name"] for x in B if x["phone"] == "5000009004"])
        ok("08 the tracker's 'Expired Unresolved' rows are out (%d), nobody else" % len(exp), "June Walk" in M and "June Walk" not in N and len(exp) > 3 and not exp & set(P))
        ks = lambda r, u: {g["k"]: [x for _h, rs in g["subs"] for x in rs] for g in r["groups " + u]}; al, sv = ks(b, "alisha"), ks(b, "shivani")
        ok("09 Alisha's grace: not the one reached on an earlier day, and nobody else missing; he stays on Shivani's", "Reached Walk" not in [x["name"] for x in al["grace"]] and "Reached Walk" in [x["name"] for x in ks(a, "alisha")["grace"]] and "Reached Walk" in [x["name"] for x in sv["grace"]]
           and {x["name"] for x in sv["grace"]} - {x["name"] for x in al["grace"]} == {x["name"] for x in b["fu"]["grace"] if x["reached_before"]} & {x["name"] for x in sv["grace"]}, [x["name"] for x in al["grace"]][:9])
        g = [x for x in b["fu"]["grace"] if not x["reached_before"]]; L = b["line"]
        ok("10 her figure, on the page and for her home, is those people; every other figure as the list says", L["grace_left"] == dict(reached=sum(x["reached_today"] for x in g), called=sum(x["line_today"] for x in g), due=len(g)) and [z["fig"] for z in b["groups alisha"] if z["k"] == "grace"][0] == [L["grace_left"][k] for k in ("reached", "called", "due")]
           and L["grace"]["due"] == len(b["fu"]["grace"]) and L["overdue"]["due"] == len(b["fu"]["overdue"]) and len(g) < len(b["fu"]["grace"]), L)
        rows = lambda r, u: [(x["kind"], x["phone"], x["name"]) for k in W.FOUR for x in r["api " + u][1]["tabs"][k]]
        once = all(len(rows(b, u)) == len(set(rows(b, u))) for u in ("shivani", "alisha", "shavez", "reception")); both = [x[2] for x in rows(b, "shivani") if x[1] == "5000009001"]
        ok("11 the staff page: each patient once, both of a family, and the line says whom else the call is about", once and sorted(both) == ["Ram Made", "Sita Made"] and "same number: Ram Made, due" in b["page shivani"][2] and not re.search(r"None|undefined|\{\{|\{%", re.sub(r"<script.*?</script>|<style.*?</style>", "", b["page shivani"][2], flags=re.S)), both)
        W2 = ("wa", "mine"); ok("12 WhatsApp, Handled today, the missed calls and who may open the page: as before", all(W.panel(a["page " + u][2], k) == W.panel(b["page " + u][2], k) for u in ("shivani", "alisha", "shavez") for k in W2) and all(ks(a, u)["missed"] == ks(b, u)["missed"] for u in ("shivani", "shavez")) and b["other"][0] == 403)
        build(T2, ref=False); q = run(por, new, T2, wa); Q = nm(flat(q))
        ok("13 the patient list cannot be read: the page stands, both of a family still listed, no other's ID shown", "Ram Made" in Q and "Sita Made" in Q and Q["Sita Made"]["cid"] == "" and Q["Ram Made"]["cid"] == "9701", Q.get("Sita Made"))
        x, y = clears(old + "/processor.py", T), clears(new + "/processor.py", T)
        ok("14 the engine: a sent-back row more than 60 days old is cleared, with its reason; the others as before", x[1]["F1"][0] == "Open" and y[1]["F1"] == ["Cleared", "more than 60 days past the due date"] and {k: v for k, v in x[1].items() if k != "F1"} == {k: v for k, v in y[1].items() if k != "F1"} and y[1]["F2"][0] == y[1]["F4"][0] == "Open" and y[1]["F3"][0] == "Cleared", y)
        rd = lambda d: open(d + "/reception_home.py", encoding="utf-8", newline="").read(); s = rd(new)
        ok("15 Alisha's home reads her own figure, nothing else on the homes moved", s.count("grace_left") == 2 and s.replace("(d.grace_left||d.grace)[k]", "d.grace[k]").replace("CF&&(CF.grace_left||CF.grace))", "CF&&CF.grace)") == rd(old))
        src = open(new + "/calls_console.py", encoding="utf-8").read(); st = open(new + "/calls_staff.py", encoding="utf-8").read()
        def mut(f, t, p, r_): assert t.count(p) == 1, p; return run(por, new, T, wa, [(f, t.replace(p, r_))])
        m1 = mut("calls_console.py", src, '-x["dd"].toordinal()', 'x["dd"].toordinal()'); m2 = mut("calls_console.py", src, ' if _cid_key(_c) not in r["others"]]', "]"); m3 = mut("calls_console.py", src, "if fu_same(x, n_)), None)", "), None)")
        m4 = mut("calls_staff.py", st, 'if not r.get("before")], fig', "], fig"); m5 = mut("calls_console.py", src, '"expired unresolved"', '"x"'); m6 = mut("calls_console.py", src, 'r.get("shared") and r.get("cid")', "False")
        ok("16 controls: the order, the family's visit, one row a number, her grace, June, 'not coming' for both -- each seen", dues(m1, "lapsed") != dues(b, "lapsed") and "Mohan Walk" not in nm(flat(m2)) and len([1 for z in flat(m3) if z["phone"] == "5000009001"]) == 1
           and "Reached Walk" in [z["name"] for z in ks(m4, "alisha")["grace"]] and "June Walk" in nm(flat(m5)) and "Meena Walk" not in nm(flat(m6)))
    except Exception as ex:                                         # noqa: BLE001
        import traceback; ok("the walk ran", False, traceback.format_exc()[-500:])
    finally:
        shutil.rmtree(T, ignore_errors=True); shutil.rmtree(T2, ignore_errors=True)
    print("RESULT S1426 %d/16" % sum(R))

if __name__ == "__main__":
    dump(*sys.argv[2:5]) if sys.argv[1] == "dump" else walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
