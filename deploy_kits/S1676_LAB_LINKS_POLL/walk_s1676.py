#!/usr/bin/env python3
"""walk_s1676.py -- S1676_LAB_LINKS_POLL on MADE-UP data. walk_s1676.py <dir with the lab_day_report.py + lab_msg.py to test> <the finance dir>
A temp copy of the finance dir's lab modules with the two files under test laid over them, a made-up lab.db and finance.db (the lab
login lists as the box holds them today). (1) the day report's staff link goes by job; (2) the mobile's poll writes 'seen' once in a
minute of polls, then again after it (the clock moved), and still answers each poll. Run on the live files: red. Last line: RESULT S1676 n/m."""
import glob, importlib, os, shutil, sqlite3, sys, tempfile
NEW, FIN = (os.path.abspath(x) for x in sys.argv[1:3])
T = tempfile.mkdtemp(prefix="w1676_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(T, ignore_errors=True); print("RESULT S1676 %d/%d" % (sum(res), len(res))); sys.exit(0 if res and all(res) else 1)
for p in glob.glob(os.path.join(FIN, "*.py")):
    shutil.copy(p, T)
for n in ("lab_day_report.py", "lab_msg.py"):
    shutil.copy(os.path.join(NEW, n), T)
os.environ["LAB_HOME"] = T; os.environ["LAB_DB"] = os.path.join(T, "lab.db")
sys.path.insert(0, T); sys.dont_write_bytecode = True
FDB = os.path.join(T, "finance.db")
c = sqlite3.connect(FDB); c.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
c.executemany("INSERT INTO setting VALUES (?,?)", [("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra"), ("lab.dth.logins", "sandeep,surendra,ranjit,vikky"),
               ("lab.reception.logins", "shivani,alisha,shavez")]); c.commit(); c.close()
def fdb():
    x = sqlite3.connect(FDB); x.row_factory = sqlite3.Row; return x
try:
    import lab_staff as LS
    LS._fin_db = fdb
    import lab_day_report as R
    import lab_msg as M
except Exception as ex:
    ok("the lab modules import", False, repr(ex)); fin()
U = {k: (R.job_url(k) if hasattr(R, "job_url") else None) for k in ("sukhveer", "sandeep", "surendra", "ranjit", "vikky", "shavez")}
ok("L01 Sukhveer (NK lab staff) -> /finance/lab/pending", U["sukhveer"] == "/finance/lab/pending", U)
ok("L02 Sandeep, Surendra (DTH) -> /finance/lab/dth", U["sandeep"] == U["surendra"] == "/finance/lab/dth", U)
ok("L03 a collector who is not DTH (Shavez) -> /finance/lab/c", U["shavez"] == "/finance/lab/c", U)
D = {"dth": {"staff": [{"login": "sukhveer", "name": "Sukhveer", "taps": 1}, {"login": "sandeep", "name": "Sandeep", "taps": 1}]},
     "slips": {"staff": [{"login": "sukhveer", "n": 2, "missing": []}]}, "reception": {}, "money": {}}
try:
    rows = {r["key"]: r for r in R.staff_rows(D, "2026-12-25")}
except Exception as ex:
    rows = {}; print("staff_rows: %r" % ex)
ok("L04 the report's row: Sukhveer on the DTH morning list still gets his own page, not /finance/lab/dth or /c",
   rows.get("s:sukhveer", {}).get("url") == "/finance/lab/pending", {k: v.get("url") for k, v in rows.items()})
ok("L05 ... and Sandeep's row /finance/lab/dth", rows.get("s:sandeep", {}).get("url") == "/finance/lab/dth", {k: v.get("url") for k, v in rows.items()})
# --- the poll
from flask import Flask
app = Flask("w1676")
M._key_ok = lambda: True
lc = sqlite3.connect(os.environ["LAB_DB"])
try:
    import lab_journey as J
    J.ensure(lc) if hasattr(J, "ensure") else None
except Exception:
    pass
import lab_msg_watch as V
V.ensure(lc); lc.commit()
lc.execute("CREATE TABLE IF NOT EXISTS w_log (k TEXT)")
lc.execute("CREATE TRIGGER IF NOT EXISTS w_i AFTER INSERT ON lab_msg_kv BEGIN INSERT INTO w_log VALUES (NEW.k); END")
lc.execute("CREATE TRIGGER IF NOT EXISTS w_u AFTER UPDATE ON lab_msg_kv BEGIN INSERT INTO w_log VALUES (NEW.k); END")
lc.commit()
def poll():
    with app.test_request_context("/finance/api/lab/msg/next?b=57"):
        r = M.api_next()
        r = r[0] if isinstance(r, tuple) else r
        return r.status_code
codes = [poll() for _ in range(6)]
n1 = lc.execute("SELECT COUNT(*) FROM w_log WHERE k='seen'").fetchone()[0]
ok("P01 six polls in a few seconds: each answered 200", codes == [200] * 6, codes)
ok("P02 ... and 'seen' written ONCE", n1 == 1, n1)
ok("P03 the battery written with it", lc.execute("SELECT v FROM lab_msg_kv WHERE k='battery'").fetchone() == ("57",))
if hasattr(M, "_SEEN"):
    M._SEEN["at"] -= 61
poll()
n2 = lc.execute("SELECT COUNT(*) FROM w_log WHERE k='seen'").fetchone()[0]
ok("P04 a minute later the next poll writes 'seen' again (the doctor's phones check keeps its minute)", n2 == 2, n2)
fin()
