#!/usr/bin/env python3
"""walk_s1359.py <dir holding the finance modules> <a database with the live schema> -- made-up rows. 'RESULT S1359 n/7'. CONTROL: today's file red."""
import os, shutil, sqlite3, sys, tempfile
D, SCHEMA = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); T = tempfile.mkdtemp(prefix="w1359_"); DB = os.path.join(T, "f.db")
os.environ.update(FINANCE_DB=DB, RECORDS_NOW="2027-03-10T12:00:00", S1359_OFF=os.path.join(T, "off"), RECORDS_WA_DIR=T, RECORDS_WA_FROM="2027-01-01")
sys.path = [D] + [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
RES = []
def t(n, f):
    try:
        r = f(); c, w = (r if isinstance(r, tuple) else (r, ""))
    except Exception as ex:                              # noqa: BLE001
        c, w = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(w)[:200]))
s = sqlite3.connect("file:%s?mode=ro" % SCHEMA, uri=True); c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
for (q,) in s.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='table' DESC"):
    try:
        c.execute(q)
    except sqlite3.Error:
        pass
import records as R
R.wa_ensure(c)
add = lambda i, st, by="": c.execute("INSERT INTO record_wa (msg_id, received_at, mtype, state, drive_id, answered_by) VALUES (?,?,'image',?,?,?)", ("walk%d" % i, "2027-02-%02d 10:00:00" % i, st, "drive%d" % i, by))
for i in range(1, 6):
    add(i, "saved")
add(6, "not_report", "shavez"); add(7, "filed", "manoj"); add(8, "new"); c.commit()
wa = lambda: [i for i in R.check_items(c) if i["kind"] == "wa"]
st = lambda: {r[0]: r[1] for r in c.execute("SELECT state, COUNT(*) FROM record_wa GROUP BY state")}
t("R1 no WhatsApp photo on Check karein, for anybody", lambda: (wa() == [], len(wa())))
t("R2 the count on his console is without them", lambda: (R.check_line(c)[1] == 0, R.check_line(c)))
def r3():
    open(os.environ["S1359_OFF"], "w").close(); n = len(wa()); os.remove(os.environ["S1359_OFF"]); return n == 5 and "S1359_OFF" in dir(R), n
t("R3 its switch brings the old list back", r3)
t("R4 the waiting ones are closed under their tag, the others untouched", lambda: (len(R.s1359_close(c)) == 5 and st() == {"not_report": 6, "filed": 1, "new": 1}
   and c.execute("SELECT COUNT(*) FROM record_wa WHERE answered_by='shavez'").fetchone()[0] == 1, st()))
t("R5 no file reference is lost", lambda: "s1359_close" in dir(R) and c.execute("SELECT COUNT(*) FROM record_wa WHERE drive_id<>''").fetchone()[0] == 8)
t("R6 a second run closes nothing", lambda: R.s1359_close(c) == [])
t("R7 the undo reopens exactly those", lambda: (R.s1359_reopen(c) == 5 and st() == {"saved": 5, "not_report": 1, "filed": 1, "new": 1}, st()))
print("RESULT S1359 %d/%d" % (sum(RES), len(RES))); shutil.rmtree(T, ignore_errors=True)
