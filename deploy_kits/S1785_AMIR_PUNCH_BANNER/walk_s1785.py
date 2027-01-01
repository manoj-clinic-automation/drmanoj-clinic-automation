#!/usr/bin/env python3
"""walk_s1785.py <folder of the finance files> -- S1785 on made-up data: 0 = all green.  The files before S1785 are the control (red)."""
import os, re, sqlite3, sys, types
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
bad = 0
def ck(what, ok):
    global bad
    bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
import amir_day as AD, amir_page as P
real = dict(j=P.jobs, e=P._month_export, r=P._reports, t=P._taps)
# ---- the scanned bills against his tap and Marg's report (F-2561)
DAY = "2026-12-31"
P._taps = lambda cx, day: {}
reps = getattr(P, "_reps", None); bills_of = getattr(P, "_anydesk_bills", None); P._reps = lambda *a: []; P._anydesk_bills = lambda *a: []
P._scan_asks = lambda cx: ([], [])
P._reports = lambda cx, S, day, T, t2, ask, now: dict(need=False, rows=[], waiting=False, job=None)
P.AV = types.SimpleNamespace(spine=lambda: types.SimpleNamespace(close=lambda: None), model=lambda *a: dict(receive=[], issue=[], held=[]), next_voucher=lambda M: None, tapped_today=lambda cx, d: "", ensure=lambda cx: None)
no_numbers = sqlite3.connect(":memory:"); no_numbers.execute("CREATE TABLE amir_marg_no (ref TEXT PRIMARY KEY, no)")
def page(scans, tap="2026-12-31 09:15:00", report=""):
    P._month_export = lambda cx, k, f, l: report
    S = types.SimpleNamespace(ticks={1: dict(done_at="2026-12-31 08:54:00", note="remote"), 2: dict(done_at=tap)} if tap else {1: dict(done_at="x", note="remote")},
                              scans=scans, jobs={}, rates=[], expiry=[], bills={}, exports=[], neft_ok={})
    J = P.jobs(no_numbers, S, DAY)[0]
    return J[0] if J and J[0].key == "bills" else None
b = lambda i, utc: dict(id=i, supplier="SAMPLE PHARMA %d" % i, bill_date="2026-12-30", bill_no="X%d" % i, created_at=utc)
j = page([b(1, "2026-12-31 02:30:00")], tap="")
ck("W03 before his tap: a scanned bill is asked", j is not None and "Marg में डालिए" in j.title)
ck("W04 after his tap, no report yet: it is not asked again", page([b(1, "2026-12-31 02:30:00")]) is None)
j = page([b(1, "2026-12-31 02:30:00")], report="2026-12-31 09:40:00")
ck("W05 the report came without it: 'not found in Marg'", j is not None and "नहीं मिला" in j.title and len(j.rows) == 1)
j = page([b(2, "2026-12-31 03:55:00")])
ck("W06 scanned 09:25, ten minutes after his tap: asked as new", j is not None and "नहीं मिला" not in j.title)
j = page([b(2, "2026-12-31 04:20:00")], report="2026-12-31 09:40:00")
ck("W07 scanned 09:50, after the report: asked as new, never 'not found'", j is not None and "नहीं मिला" not in j.title and len(j.rows) == 1)
j = page([b(1, "2026-12-31 02:30:00"), b(2, "2026-12-31 04:20:00")], report="2026-12-31 09:40:00")
ck("W08 one missing, one new: only the missing one is 'not found'", j is not None and "नहीं मिला" in j.title and len(j.rows) == 1 and "SAMPLE PHARMA 1" in j.rows[0][0])
j = page([b(2, "2026-12-31 03:55:00")], report="2026-12-31 09:40:00")
ck("W09 scanned 09:25, the report of 09:40 lacks it: 'not found'", j is not None and "नहीं मिला" in j.title)
from flask import Flask
db = sqlite3.connect(":memory:"); db.row_factory = sqlite3.Row; app = Flask("w")
db.execute("CREATE TABLE amir_marg_no (ref TEXT PRIMARY KEY, no TEXT NOT NULL, at TEXT NOT NULL, by_user TEXT)")
# ---- the bar of steps, put off, close with work left (D1789)
db.executescript("""CREATE TABLE amir_job_tap (id INTEGER PRIMARY KEY, at, day, by_user, key, said, detail); CREATE TABLE amir_step_log (id INTEGER PRIMARY KEY, day, step, done_at, by_user, note, replaces);
CREATE TABLE amir_day (day PRIMARY KEY, opened_at); CREATE TABLE amir_visit (day PRIMARY KEY, sent_at); CREATE TABLE purchase_audit (at,who,action,ref,detail);""")
A = [P.Job("bills", "B", [("<b>S</b>", "")], (("done", "x"),), "bills left"), P.Job("vch:RECEIVE", "V", [("CHEXID D", "0:4")], (("done", "x"),), "voucher left")]
R0 = dict(need=True, waiting=False, rows=[], job=P.Job("reports", "R", [("1", ""), ("2", "")], (("done", "x"),), "reports left"))
has = hasattr(P, "_bar")
def scr(*a, **k):
    try:
        return P.screen(*a, **k) if has else ""
    except Exception as e:
        return "FAULT %s" % e
def bar(h):
    return [(c.split(), t) for c, t in re.findall(r"<a class='([^']*)' href='[^']*'[^>]*><i>(.*?)</i>", h.split("</nav>")[0])]
h = scr(A, [], R0, DAY)
ck("W02 seven steps on top, each one a link; the page leads to the first with work", len(bar(h)) == 7 and bar(h)[1] == (["c"], "2") and bar(h)[2] == (["d"], "✓"))
h = scr(A, [], R0, DAY, (), 3)
ck("W26 he taps step 4: its voucher, whatever is open before it", "value='vch:RECEIVE'" in h and "c" in bar(h)[3][0])
h = scr([A[0]], [A[1]], R0, DAY, (), 3)
ck("W27 a put-off job stays in its step, yellow, and can be done there", "value='vch:RECEIVE'" in h and "l" in bar(h)[3][0])
h = scr([], A, dict(need=False), DAY)
ck("W28 only put-off jobs left: the last step, with the list and the way out", "c" in (bar(h) or [([], "")] * 7)[6][0] and "value='shut'" in h and h.count("class=li") == 2)
h = scr(A, [], R0, DAY, [(0, "Punch", "08:54")], 6)
ck("W29 the last step lists what is left and what is done", all(x in h for x in ("2 report", "STOCK RECEIVE voucher", "Punch", "✓ 08:54", "value='shut'")))
h = scr(A, [], R0, DAY, (), None, "", True)
ck("W30 closed with work left: it says so, and opens again", "value='open'" in h and "3 काम" in h)
S = types.SimpleNamespace(closed=None, s738=[], s738_ok=True, done={3: False}, bills=dict(today=[], carry=[]), ticks={}, day=DAY)
ok = has and P.shut(db, S, DAY, "amir", A) and not P.shut(db, S, DAY, "amir", A)
L = db.execute("SELECT step, note FROM amir_step_log").fetchall()
ck("W31 closing writes the close once, with what was left; 'his work done' is not claimed", ok and [tuple(r) for r in L] == [(7, "close")] and "voucher left" in db.execute("SELECT detail FROM purchase_audit").fetchone()[0])
db.execute("DELETE FROM amir_step_log"); real_jobs = P.jobs
P.jobs = lambda cx, S, day: (list(A), [], dict(R0, M={}))
def look(q):
    with app.test_request_context("/finance/amir?" + q):
        return P.preview(db, types.SimpleNamespace(ticks={1: dict(done_at=DAY + " 08:54:00", note="punched")}), DAY)
n0 = db.total_changes
h = look("key=bills&v=done") if has else ""
ck("W32 the owner's look goes on as if he had tapped, and writes nothing", "value='vch:RECEIVE'" in h and "name=d value='bills'" in h and db.total_changes == n0)
ck("W33 ... and closes the same way", has and "value='open'" in look("d=bills&v=shut") and db.total_changes == n0)
P.jobs = real_jobs
def trial(said):
    for t in ("amir_job_tap", "amir_step_log", "amir_day", "amir_visit"):
        db.execute("DELETE FROM " + t)
    db.execute("INSERT INTO amir_step_log (day,step,done_at,by_user,note) VALUES (?,1,?,'amir','punched')", (DAY, DAY + " 05:23:00"))
    db.execute("INSERT INTO amir_job_tap (at,day,by_user,key,said) VALUES (?,?,'amir','bills',?)", (DAY + " 05:24:00", DAY, said))
    db.execute("INSERT INTO amir_day VALUES (?,?)", (DAY, DAY + " 05:23:00"))
    n = P.fresh(db, DAY, DAY + " 08:00:00") if has else -1
    return n, [db.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in ("amir_job_tap", "amir_step_log", "amir_day")]
ck("W34 the owner's trial of the morning is taken out whole", trial("later") == (2, [0, 0, 0]))
ck("W35 ... never when something was said done", trial("done") == (0, [1, 1, 1]))
db.executescript("DELETE FROM amir_job_tap; DELETE FROM amir_step_log; DROP TABLE amir_job_tap;")
# ---- the turn of the month (F-2562)
P._month_export, P._reports = real["e"], real["r"]
P.AV.tapped_today = lambda cx, day: ""
db.executescript("CREATE TABLE purchase_export (type,period_from,period_to,received_at); CREATE TABLE bws_mark (id,month,state); CREATE TABLE mi_file (type,verdict,received_at);")
def came(f, l, at):
    for k in ("ITEMWISE", "BILLWISE"):
        db.execute("INSERT INTO purchase_export VALUES (?,?,?,?)", (k, f, l, at))
def ask(day, scans=(), months=()):
    S = types.SimpleNamespace(ticks={1: {}}, scans=list(scans), exports=[dict(kind="ITEMWISE", have=False), dict(kind="BILLWISE", have=False)], batchstock={}, s864=list(months))
    return [(r["first"], r["last"], r["st"]) for r in P._reports(db, S, day, {}, "", [], day + " 09:30:00")["rows"]]
old, jan = dict(bill_date="2026-12-31"), dict(bill_date="2027-01-01")
D, one = [("2026-12-01", "2026-12-31", "todo")] * 2, [("2027-01-01", "2027-01-01", "todo")] * 2
db.executescript("CREATE TABLE purchase_bill (id,bill_date,amount_p);")
dec = dict(month="2026-12", first="2026-12-01", last="2026-12-31", kinds=[("BILLWISE", "x")])
came("2026-12-01", "2026-12-31", "2026-12-31T09:43:21")
ck("W10 1-Jan, nothing of January yet: December's pair, 1st to 31st, and nothing else", ask("2027-01-01") == D)
ck("W11 the month's own ask is not said twice", ask("2027-01-01", months=[dec]) == D)
came("2027-01-01", "2027-01-01", "2027-01-01T09:40:00")
ck("W12 a report of January does not answer it", ask("2027-01-01") == D)
ck("W13 1-Jan with a bill of January: both pairs", [r[:2] for r in ask("2027-01-01", [jan])] == [D[0][:2]] * 2 + [one[0][:2]] * 2)
came("2026-12-01", "2026-12-31", "2027-01-01T09:50:00")
ck("W14 December's pair answers it; nothing is left to export", ask("2027-01-01") == [])
ck("W15 4-Jan, December closed: this month's pair", ask("2027-01-04") == [("2027-01-01", "2027-01-04", "todo")] * 2)
ck("W16 4-Jan, a bill of 31-Dec still not in Marg: December's pair again, and this month's", ask("2027-01-04", [old]) == D + [("2027-01-01", "2027-01-04", "todo")] * 2)
db.execute("DELETE FROM purchase_export"); came("2026-11-01", "2026-11-30", "2026-12-01T08:52:00")
ck("W17 20-Dec, November closed: 1-Dec to 20-Dec, as every visit", ask("2026-12-20") == [("2026-12-01", "2026-12-20", "todo")] * 2)
P._reports = lambda cx, S, day, T, t2, ask, now: dict(need=False, rows=[], waiting=False, job=None)
def turn(f, l):
    P._month_export = lambda cx, k, a, b: "2027-01-01 09:40:00" if f <= a and b <= l else ""
    S = types.SimpleNamespace(ticks={1: dict(done_at="x", note="remote"), 2: dict(done_at="2027-01-01 09:15:00")}, scans=[dict(id=1, supplier="SAMPLE", bill_date="2026-12-31", bill_no="1",
                              created_at="2027-01-01 02:30:00")], jobs={}, rates=[], expiry=[], bills={}, exports=[], neft_ok={})
    P.jobs = real["j"]
    return [j for j in P.jobs(db, S, "2027-01-01")[0] if j.key == "bills"]
ck("W18 a bill of 31-Dec is not 'not found' because January's report came", turn("2027-01-01", "2027-01-01") == [])
ck("W19 it is when December's report came without it", [("नहीं मिला" in j.title) for j in turn("2026-12-01", "2026-12-31")] == [True])
# ---- a return the newer bill list left out (F-2563)
import scan_register as SR
q = sqlite3.connect(":memory:"); q.row_factory = sqlite3.Row
q.executescript("""CREATE TABLE purchase_export (md5,type,period_from,period_to,superseded_by); CREATE TABLE purchase_bill (id,supplier_norm,bill_no,bill_date,month,amount_p,bw_md5,sw_md5);
CREATE TABLE purchase_line (supplier_norm,bill_no,bill_date,source_md5);
INSERT INTO purchase_export VALUES ('b1','BILLWISE','2026-12-01','2026-12-31','b2'),('b2','BILLWISE','2026-12-01','2026-12-31',NULL),('i1','ITEMWISE','2026-12-01','2026-12-31',NULL),('i0','ITEMWISE','2026-12-01','2026-12-20','i1');
INSERT INTO purchase_bill VALUES (1,'S','9','2026-12-02','2026-12',-100,'b1',NULL),(2,'S','10','2026-12-02','2026-12',-200,'b1',NULL),(3,'S','77','2026-12-03','2026-12',500,'b2',NULL);
INSERT INTO purchase_line VALUES ('S','9','2026-12-02','i1'),('S','10','2026-12-02','i0');""")
kept = getattr(SR, "_s740_kept", lambda c: [])
ck("W20 a return the item list still prints is kept; one it no longer prints is not", [b["id"] for b in kept(q)] == [1])
q.execute("INSERT INTO purchase_bill VALUES (4,'T','5','2026-12-04','2026-12',-50,'b2',NULL)")
ck("W21 a bill list that prints returns is believed", kept(q) == [])
# ---- an expired batch's voucher is answered by a Batch Stock, never by a purchase report (F-2564)
P.jobs = real["j"]; P._month_export = lambda cx, k, a, b: "2027-01-01 09:55:00"; P._reports = real["r"]
db.executescript("CREATE TABLE stock_expiry_run (id INTEGER PRIMARY KEY, export_md5); DROP TABLE mi_file; CREATE TABLE mi_file (md5,type,verdict,received_at,date_from,date_to);"); P._reps = reps or (lambda *a: [])
def expired(tapped=True):
    P._taps = lambda cx, day: {"expired": dict(key="expired", said="done", at="2027-01-01 09:40:00", day="2027-01-01")} if tapped else {}
    S = types.SimpleNamespace(ticks={1: dict(done_at="x", note="remote")}, scans=[], jobs={}, rates=[], bills={}, exports=[], neft_ok={}, batchstock={},
                              expiry=[("expired", "<li>SAMPLE 60 &middot; B1 &middot; 1:4</li>", "x", False)])
    J, _l, R = P.jobs(db, S, "2027-01-01")
    return [j.key for j in J], [j.key for j in J if j.key == "rep:BATCH"] and ["BATCH"], J
ck("W22 it is asked; once done, the purchase report of 09:55 does not bring it back", expired(False)[0][0] == "expired" and "expired" not in expired()[0])
ck("W23 the Batch Stock is asked after it", "BATCH" in expired()[1])
db.executescript("INSERT INTO mi_file VALUES ('m1','BATCH_STOCK','VERIFIED','2027-01-01T10:05:00','2026-12-31','2026-12-31');")
ck("W24 a Batch Stock not read yet does not bring it back", "expired" not in expired()[0])
db.executescript("INSERT INTO stock_expiry_run (export_md5) VALUES ('m1');")
ck("W42 a Batch Stock as on yesterday does not hold today's voucher: it is asked still", "BATCH" in expired()[1])
db.executescript("INSERT INTO mi_file VALUES ('m2','BATCH_STOCK','VERIFIED','2027-01-01T10:09:00','2027-01-01','2027-01-01');")
ck("W43 as on today it answers", "BATCH" not in expired()[1])
ck("W25 one that is read and still shows it does", expired()[0][0] == "expired")
# ---- the other reports, each with its steps, only when needed (D1791)
r = expired()[2]; x = {j.key: j for j in r}
ck("W44 the salt and the category list once a month, each with its steps and pictures", all(k in x and x[k].more.count("<li>") >= 5 and "/finance/flows/pic/" in x[k].more for k in ("rep:SALT", "rep:CATEGORY")) if has else False)
db.executescript("INSERT INTO mi_file VALUES ('m3','SALT_WISE_ITEM_LIST','VERIFIED','2027-01-01T10:09:00','2027-01-01','2027-01-01');")
ck("W45 once in, it is not asked again", has and "rep:SALT" not in expired()[0] and "rep:CATEGORY" in expired()[0])
db.executescript("DELETE FROM mi_file WHERE type='BATCH_STOCK';")
b1 = {j.key: j for j in expired()[2]}.get("rep:BATCH")
ck("W46 the Batch Stock's steps name today's date", b1 is not None and "01-01-2027" in getattr(b1, "more", "") and b1.more.count("<li>") == 8)
H = P._reps(db, "2027-01-01", {"rep:SALT": dict(said="done", at="2027-01-01 10:00:00", day="2027-01-01")}, "2027-01-01 10:05:00", "") if reps else []
db.executescript("DELETE FROM mi_file;")
q5 = lambda m: {j.key: j for j in reps(db, "2027-01-01", {"rep:SALT": dict(said="done", at="2027-01-01 10:00:00", day="2027-01-01")}, "2027-01-01 10:%02d:00" % m, "")} if reps else {}
ck("W47 after his tap it waits twelve minutes, then asks again", bool(q5(5)) and q5(5)["rep:SALT"].wait and not q5(15)["rep:SALT"].wait and "फिर" in q5(15)["rep:SALT"].title)
pr = P.Job("reports", "R", [("1", "")], (("done", "x"),), "r")
h = scr([x["rep:SALT"]] if "rep:SALT" in x else [], [], dict(need=True, waiting=False, rows=[], job=pr), DAY)
ck("W48 the purchase pair comes first, the others after it", "value='reports'" in h and "इस step में 2" in h)
ck("W49 the steps of a purchase report carry its own dates", hasattr(P, "_how") and all(d in P._how("ITEMWISE", "2026-12-01", "2026-12-31", DAY) for d in ("From <b>01-12-2026</b>", "To <b>31-12-2026</b>", "Purc. Rate")))
# ---- the AnyDesk days, one screen each, and Marg's number (D1790, D1791)
P._reps = lambda *a: []; P._taps = lambda cx, day: {}; P._month_export = lambda cx, k, f, l: ""; P._reports = lambda *a, **k: dict(need=False, rows=[], waiting=False, job=None)
P._scan_asks = lambda cx: ([], [])
if bills_of:
    P._anydesk_bills = bills_of
q = sqlite3.connect(":memory:"); q.row_factory = sqlite3.Row
q.executescript("""CREATE TABLE purchase_scan_link (bill_id, asset_bill_id); INSERT INTO purchase_scan_link VALUES (11, 501), (12, 502), (13, 503);
CREATE TABLE amir_step_log (id INTEGER PRIMARY KEY, day, step, done_at, by_user, note, replaces); CREATE TABLE purchase_audit (at,who,action,ref,detail);
INSERT INTO amir_step_log (day,step,done_at,by_user,note) VALUES ('2026-12-16',1,'2026-12-16 18:59:00','amir','punched'), ('2026-12-18',1,'2026-12-18 08:51:00','amir','punched');
CREATE TABLE purchase_export (md5, type, received_at, superseded_by);
INSERT INTO purchase_export VALUES ('a','BILLWISE','2026-12-13T09:33:00',NULL), ('b','BILLWISE','2026-12-17T09:03:00',NULL), ('c','BILLWISE','2026-12-18T09:34:00',NULL), ('d','BILLWISE','2026-12-31T09:23:00',NULL), ('z','BILLWISE','2026-12-31T09:43:00',NULL);
CREATE TABLE purchase_bill (id, supplier_norm, bill_no, bill_date, amount_p, first_seen_day, bw_md5, sw_md5);
INSERT INTO purchase_bill VALUES (11,'SAMPLE ONE','A1','2026-12-28',430100,'2026-12-31','z',''), (12,'SAMPLE TWO','A2','2026-12-15',100000,'2026-12-17','z',''),
 (13,'SAMPLE SIX','A3','2026-12-30',100000,'2026-12-31','z',''), (14,'SAMPLE DESK','A4','2026-12-16',100000,'2026-12-18','z','');""")
for d in ("DDL_NO",):
    q.execute(getattr(P, d, "SELECT 1"))
AD._off = getattr(AD, "_off", None)
K = types.ModuleType("anydesk_book"); sys.modules["anydesk_book"] = K
vis = lambda a, b, name="Amir", ok=True: {"from": a, "to": b, "in": ok, "name": name, "day": a[:10]}
K.visits = lambda cx: [vis("2026-12-31 08:50:00", "2026-12-31 09:55:00"), vis("2026-12-18 08:00:00", "2026-12-18 08:10:00", "Ram Singh (Marg)"), vis("2026-12-16 18:57:00", "2026-12-16 19:17:00")]
def cards(day="2027-01-01", note="punched"):
    S = types.SimpleNamespace(ticks={1: dict(done_at=day + " 08:54:00", note=note)}, scans=[], jobs={}, rates=[], expiry=[], bills={}, exports=[], neft_ok={}, s1256_register=[])
    return [j for j in P.jobs(q, S, day)[0] if j.key.startswith("reg:")]
C = cards()
ck("W36 each AnyDesk day its own screen, the newest first, known from the log though he said 'punched' (16-12)", [j.key for j in C] == ["reg:2026-12-31", "reg:2026-12-16"])
ck("W37 it says he did them by AnyDesk, and on which day", bool(C) and "31-12-2026" in C[0].title and "AnyDesk" in C[0].title and "2 bill" in C[0].title)
ck("W38 a bill entered at the counter, and another man's visit, are not among them", bool(C) and "SAMPLE DESK" not in str([j.rows for j in C]))
ck("W39 each bill has a box for its Marg number", bool(C) and all("name='mb:%d'" % i in str(C[0].rows) for i in (11, 13)))
ck("W50 'already written' is offered only where he has stood at the counter since", [len(j.buttons) for j in C] == [1, 2])
ck("W40 nothing of it while he is on AnyDesk", bool(C) and cards(note="remote") == [])
keep = getattr(P, "_keep_numbers", None); St = types.SimpleNamespace(ticks={1: dict(done_at="2027-01-01 08:54:00", note="punched")}, scans=[], jobs={}, rates=[], expiry=[], bills={}, exports=[], neft_ok={}, s1256_register=[])
left = lambda: [b for j in cards() for b in getattr(j, "bills", [])]
if bills_of:
    keep(q, "amir", {"mn:501": "77", "mb:13": " 1482 ", "mb:12": "<b>", "v": "done"})
    P.apply(q, St, "2027-01-01", "amir", "reg:2026-12-31", "done")
ck("W41 a number typed beside the scan or beside the bill settles it; an odd one is not kept", bool(bills_of) and left() == [12] and P._bill_no(q, 11) == "77" and P._bill_no(q, 12) == "")
n1 = bills_of and P.apply(q, St, "2027-01-01", "amir", "reg:2026-12-16", "done")
ck("W51 without a number a bill stays asked", n1 is False and left() == [12])
n2 = bills_of and P.apply(q, St, "2027-01-01", "amir", "reg:2026-12-16", "old")
ck("W52 'already written' settles the day", n2 is True and left() == [])
# ---- the bills: a box on an AnyDesk day, all in one file
P._month_export = lambda cx, k, f, l: ""
S = lambda note: types.SimpleNamespace(ticks={1: dict(done_at="x", note=note)}, scans=[b(1, "2026-12-31 02:30:00"), b(2, "2026-12-31 02:31:00")], jobs={}, rates=[], expiry=[], bills={}, exports=[], neft_ok={})
j = [x for x in P.jobs(q, S("remote"), DAY)[0] if x.key == "bills"][0]
ck("W53 by AnyDesk each waiting bill has the box; every bill opens; all come in one file", all(("mn:%d" % i) in str(j.rows) and ("scan-file/%d'" % i) in str(j.rows) for i in (1, 2)) and "zip=1" in getattr(j, "more", ""))
j = [x for x in P.jobs(q, S("punched"), DAY)[0] if x.key == "bills"][0]
ck("W54 at the counter no box", "mn:" not in str(j.rows) and "zip=1" in getattr(j, "more", ""))
# ---- the banner: no punch on the machine (D1792)
import datetime as D, json, tempfile
try:
    import amir_punch as AP
except ImportError:
    AP = None
RT = types.ModuleType("reports_tile"); sys.modules["reports_tile"] = RT
f = os.path.join(tempfile.mkdtemp(), "s.json"); N = D.datetime(2027, 1, 1, 8, 55)
def machine(punched, heard="2027-01-01 08:52:00"):
    RT._punched_today = lambda today: punched
    open(f, "w").write(json.dumps(dict(last_contact_iso=heard)) if heard else "{")
    if AP:
        AP.STATE = f
    return AP.judge(N.date(), N)[0] if AP else ""
ck("W55 the machine works and has no punch of his: missing", machine(False) == "missing")
ck("W56 he punched: no banner", machine(True) == "punched")
ck("W57 the machine not heard for an hour, or a file that cannot be read: nothing is said about him", [machine(False, "2027-01-01 07:52:00"), machine(None), machine(False, "")] == ["unknown"] * 3)
def sc(**k):
    try:
        return P.screen(A, [], R0, DAY, [(0, "Punch", "08:54")], **k)
    except TypeError:
        return ""
h = sc(np=True)
ck("W58 the banner stands over the work, with its two buttons; step 1 is yellow, not green", "id=np" in h and "value='remote'" in h and "value='bills'" in h and "l" in (bar(h.split("</form>", 1)[1]) or [([], "")])[0][0])
ck("W59 it stands on every step, and the last one lists the punch as left", all("id=np" in sc(np=True, cur=n) for n in range(7)) and "Punch" in sc(np=True, cur=6).split("हो गया")[0].split("काम बाकी")[-1] and sc(np=True) != "")
ck("W60 without it the page is as before", "id=np" not in sc(np=False) and sc(np=False) != "")
AD._stamp = lambda: "2027-01-01T08:55:00"; AD._today = lambda: "2027-01-01"; AD._table_exists = lambda cx, n: False
q.executescript("CREATE TABLE IF NOT EXISTS amir_job_tap (id INTEGER PRIMARY KEY, at, day, by_user, key, said, detail); CREATE TABLE IF NOT EXISTS amir_day (day PRIMARY KEY, opened_at); DELETE FROM amir_step_log WHERE day='2027-01-01';")
machine(False); St.ticks = {1: dict(done_at="2027-01-01 08:54:00", note="punched")}; St.day = "2027-01-01"
np = getattr(P, "_no_punch", lambda S: None)
ck("W61 he said 'punched', the machine has none: the banner stays", np(St) is True)
ok = AP and P.apply(q, St, "2027-01-01", "amir", "punch", "remote")
ck("W62 'by AnyDesk' on the banner makes the day an AnyDesk day", bool(ok) and [tuple(r) for r in q.execute("SELECT step, note FROM amir_step_log WHERE day='2027-01-01'")] == [(1, "remote")])
St.ticks = {1: dict(done_at="2027-01-01 08:54:00", note="remote")}
ck("W63 on an AnyDesk day there is no banner", np(St) is False)
print("RESULT %d/62" % (62 - bad)); sys.exit(1 if bad else 0)
