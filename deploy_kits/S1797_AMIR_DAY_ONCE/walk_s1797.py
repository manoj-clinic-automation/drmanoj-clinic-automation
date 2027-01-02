#!/usr/bin/env python3
"""walk_s1778.py <folder of the finance files> -- S1797 on made-up data: 0 = all green.  The files before S1797 are the control (red)."""
import ast, collections, json, os, re, sqlite3, sys, types
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
bad = 0
def ck(what, ok):
    global bad
    bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
src = open("amir_day.py", encoding="utf-8").read(); n = collections.Counter(x.name for x in ast.parse(src).body if isinstance(x, ast.FunctionDef))
ck("W01 every function of amir_day.py is written once", max(n.values()) == 1 and "_before_s" not in src)
import amir_day as AD, amir_page as P
ck("W02 one answer list, 'printed' in it", AD.S814_ANS.get("printed", "").startswith("Print diya"))
# ---- the scanned bills against his tap and Marg's report (F-2561)
DAY = "2026-12-31"
P._taps = lambda cx, day: {}
P._scan_asks = lambda cx: ([], [])
P._marg_no = lambda cx, ref: ""
P._reps = lambda *a: []
P._reports = lambda cx, S, day, T, t2, ask, now: dict(need=False, rows=[], waiting=False, job=None)
P.AV = types.SimpleNamespace(spine=lambda: types.SimpleNamespace(close=lambda: None), model=lambda *a: dict(receive=[], issue=[], held=[]), next_voucher=lambda M: None, tapped_today=lambda *a: None)
def page(scans, tap="2026-12-31 09:15:00", report=""):
    P._month_export = lambda cx, k, f, l: report
    S = types.SimpleNamespace(ticks={1: dict(done_at="2026-12-31 08:54:00", note="remote"), 2: dict(done_at=tap)} if tap else {1: dict(done_at="x", note="remote")},
                              scans=scans, jobs={}, rates=[], expiry=[], bills={}, exports=[], neft_ok={})
    J = P.jobs(None, S, DAY)[0]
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
# ---- the doors
from flask import Flask
db = sqlite3.connect(":memory:", check_same_thread=False); db.row_factory = sqlite3.Row
db.executescript("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT); CREATE TABLE purchase_audit (at,who,action,ref,detail);")
who = ["manoj"]
app = Flask("w"); AD.init(app, lambda: db, lambda *r, unit=None: (dict(user=who[0], username=who[0], roles=["viewer"]), None))
c = app.test_client()
r = c.get("/finance/amir/step/6"); ck("W10 an old step address opens his page", r.status_code in (302, 303) and r.headers["Location"].endswith("/finance/amir"))
AD.ensure(db); before = "\n".join(db.iterdump())
r = c.post("/finance/amir/step/2", data=dict(tick="2")); ck("W11 a tap on an old step page writes nothing", "\n".join(db.iterdump()) == before and r.status_code == 303)
r = c.post("/finance/amir/job", data=dict(key="punch", v="yes")); ck("W12 the owner's tap on his page is refused", r.status_code == 403)
ck("W13 no link to an old step page is drawn", "<a href='/finance/amir/step/" not in src)
# ---- his work, a failing reader, the taps
S = AD.State(); S.__dict__.update(watch={}, scans=[], rates=[], jobs={}, expiry=[], stage=None, sw={}, s738=[], s740=[dict(stage="waiting")], s750=[], s849=[], s864=[], s1007=[dict(amir_said="marg_right")], s1733=[])
hw = getattr(AD, "_his_work", lambda S: None)
ck("W14 a return waiting for the dealer and a mark waiting for the owner are not his work", hw(S) == [])
S.s740 = [dict(stage="do_own")]; ck("W15 a return to key is his work", hw(S) == ["returns"])
db.execute("INSERT INTO amir_job (key,kind,subject,sub_hi,created_at,show_from) VALUES ('Q','ask','X','fixed,right','2026-12-20 08:00:00','2026-12-20 08:00:00')"); db.commit()
a = [AD._s494_tap(db, "amir", v) for v in ("ask:1:vdump", "ask:1:fixed", "ask:1:right", "junk", None)]
ck("W16 a question is answered once, by an answer it offers", a == [0, 1, 0, 0, 0] and db.execute("SELECT said_what, done_how FROM amir_job").fetchone()[:] == ("fixed", "answered"))
# ---- the six kinds of a correction pass from the register through the day to his page (S1792's dealer and date with them)
import scan_register as SR
fx = [dict(bill_id=i, month="2026-12", supplier="SAMPLE PHARMA", bill_no="B%d" % i, date="2026-12-2%d" % i, scan=None, stamp="", marg_p=100, paper_p=200, diff_p=100, items=[], numbers=["B%d" % i], kind=k, paper=p, paper_no="Z9")
      for i, (k, p) in enumerate([("dealer", "RIGHT DEALER"), ("date", "2027-01-01"), ("number", ""), ("double", ""), ("roundoff", "")])]
SR.s738_fixes = lambda cx, fast=False: [dict(f) for f in fx]
S = AD.State(); S.__dict__.update(jobs={}, bills={}); reader = getattr(AD, "_read_corrections", None)
got = []
if reader:
    reader(db, S); got = [P._fix_job(db, S, f) for f in S.s738]
txt = [" ".join(" ".join(r) for r in j.rows) for j in got if j]
ck("W17 every kind of a correction reaches his page in its own words", len(txt) == 5 and "RIGHT DEALER कीजिए" in txt[0] and "Bill की तारीख" in txt[1] and "Z9 कीजिए" in txt[2] and "दो बार" in txt[3])
print("RESULT %d/17" % (17 - bad)); sys.exit(1 if bad else 0)
