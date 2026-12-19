#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""liveread_s1495.py -- before anything is placed: the new pages drawn over THIS server's own months. Reads only.
  python3 liveread_s1495.py <new files: staff_register/ staff_ledger.py> <live staff_register dir> <scratch>
The register's database is a COPY in the scratch folder; the ledger is read (its close is asked for a dry run only); nothing is posted.
Prints counts and months, never a name or an amount. Last line 'LIVEREAD S1495: OK' or what is wrong."""
import glob, importlib.util, logging, os, re, shutil, sqlite3, sys
NEW, LIVE, SCR = [os.path.abspath(x) for x in sys.argv[1:4]]
D = os.path.join(SCR, "lr")
os.makedirs(D)
for f in glob.glob(LIVE + "/*.py") + glob.glob(LIVE + "/*.json") + glob.glob(LIVE + "/*.jsonl"):
    if ".bak" not in os.path.basename(f):
        shutil.copy(f, D)
for f in glob.glob(NEW + "/staff_register/*.py"):
    shutil.copy(f, D)
DBL = os.environ.get("LR_DB") or os.path.join(LIVE, "staff_register.db")
src, dst = sqlite3.connect("file:%s?mode=ro" % DBL, uri=True), sqlite3.connect(D + "/lr.db")
src.backup(dst)
src.close(), dst.close()
os.environ.update(SR_DB_PATH=D + "/lr.db", ATT_REGISTER_DB=D + "/lr.db", STAFF_REGISTER_DB=D + "/lr.db", NTFY_URL="")
sys.path[:0] = [D, NEW]
spec = importlib.util.spec_from_file_location("staff_register", D + "/staff_register.py")
M = importlib.util.module_from_spec(spec)
sys.modules["staff_register"] = M
spec.loader.exec_module(M)
logging.getLogger("werkzeug").disabled = True
bad = []
S, N = sys.modules.get("salary_month"), sys.modules.get("no_punch")
if S is None or S.SR is not M or N is None or N.SR is not M:
    print("LIVEREAD S1495: the new pages did not load")
    sys.exit(1)
import staff_ledger as L                                                   # noqa: E402
LJ = os.path.join(L.LEDGER_DIR, "ledger.jsonl")
before = open(LJ, "rb").read()
M.current_user = lambda req: {"user": "manoj", "role": "override", "via": "sso", "caps": {k: True for k in ("active", "maker", "check", "salary", "lock", "present", "override")}}
says = []
real = print
S.print = lambda *a, **k: says.append(" ".join(str(x) for x in a))        # a step that failed says so here
C = M.app.test_client()
con = M.get_db()
locked = {r["ym"]: r["report_html"] for r in con.execute("SELECT ym, report_html FROM locked_run WHERE status='locked'")}
cur = M._today()[:7]
months = [M._ym_shift(cur, -2), M._ym_shift(cur, -1), cur]
for ym in months:
    steps = []
    for k in range(1, 7):
        r = C.get("/register/salary/flow?ym=%s&step=%d" % (ym, k))
        t = r.get_data(as_text=True)
        ok = r.status_code == 200 and 'aria-current="step"' in t
        steps.append(ok)
        if not ok:
            bad.append("%s step %d" % (ym, k))
    if ym in locked:
        t = C.get("/register/salary/flow?ym=%s" % ym).get_data(as_text=True)
        b = locked[ym].split("<body>", 1)[1].rsplit("</body>", 1)[0].replace('<a class="doorbtn" href="javascript:window.print()">&#128424; Print / save as PDF</a>', "")
        if b not in t:
            bad.append("%s: its frozen sheets are not shown letter for letter" % ym)
        if con.execute("SELECT report_html FROM locked_run WHERE ym=?", (ym,)).fetchone()[0] != locked[ym]:
            bad.append("%s: the frozen sheets moved" % ym)
    g = S.gather(ym)
    real("   %s: %d of 6 steps drawn . %s . %d below zero" % (ym, sum(steps), "locked, its frozen sheets as they were" if ym in locked else "open at step %d" % g["now"], len(g["short"])))
days = n = 0
for r in con.execute("SELECT staff_id FROM staff WHERE active=1").fetchall():
    d, ok = N.my_days(con, r[0])
    if not ok:
        bad.append("the punch feed cannot be read")
        break
    days, n = days + len(d), n + bool(d)
real("   No Punch: %d day(s) of %d staff this month" % (days, n))
if open(LJ, "rb").read() != before:
    bad.append("the staff ledger file moved while it was read")
bad += says
real("LIVEREAD S1495: " + ("OK" if not bad else "; ".join(bad)[:600]))
sys.exit(0 if not bad else 1)
