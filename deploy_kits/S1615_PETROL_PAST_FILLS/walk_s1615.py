#!/usr/bin/env python3
"""walk_s1615.py <fills_s1615.py> -- made-up assets.db with the live tables' columns (rm.py's CREATE lines); dry writes nothing; the run
writes the two fills and two audit lines; again writes nothing; a fill already typed is not doubled; --undo voids only this kit's rows;
a database without rm_vfuel is refused. Prints PASS/FAIL and 'RESULT S1615 k/N'. The control: a run of nothing leaves the fills absent."""
import os, sqlite3, subprocess, sys, tempfile
S = sys.argv[1]; R = []
def ck(n, c, why=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:200]))
def mk(p, extra=True):
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT, name TEXT)")
    if extra:
        c.execute("CREATE TABLE rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, rupees REAL NOT NULL, litres REAL, "
                  "odometer REAL, slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
                  "voided_by TEXT NOT NULL DEFAULT '')")
    c.execute("CREATE TABLE rm_audit(id INTEGER PRIMARY KEY, at TEXT, who TEXT, job_id INTEGER, action TEXT, detail TEXT)")
    for i, k in enumerate(("vento", "scooty", "bike", "i10", "xuv"), 1):
        c.execute("INSERT INTO rm_vehicle VALUES(?,?,?)", (i, k, k.title()))
    if extra:
        c.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, by_whom, by_role, at) VALUES(2,'2026-12-18',200,'Shivani','reception','x')")
    c.commit(); c.close()
def run(p, *a):
    return subprocess.run([sys.executable, "-B", S, p] + list(a), capture_output=True, text=True).stdout
def q(p, sql, *a):
    c = sqlite3.connect(p); r = c.execute(sql, a).fetchall(); c.close(); return r
d = tempfile.mkdtemp(); p = os.path.join(d, "a.db"); mk(p)
ck("A0 control: before the run neither fill is there", q(p, "SELECT COUNT(*) FROM rm_vfuel WHERE day IN ('2026-12-20','2026-12-23')")[0][0] == 0)
o = run(p, "--dry")
ck("A1 dry: says two would be written, writes nothing", "S1615 DRY 2" in o and q(p, "SELECT COUNT(*) FROM rm_vfuel")[0][0] == 1, o)
o = run(p)
rows = q(p, "SELECT vehicle_id, day, rupees, by_whom, by_role, voided_at FROM rm_vfuel WHERE by_whom='owner (S1615)' ORDER BY day")
ck("A2 the run: scooty 20-Dec Rs 200 and bike 23-Dec Rs 200, by 'owner (S1615)', live", "S1615 WRITTEN 2" in o and rows == [(2, "2026-12-20", 200.0, "owner (S1615)", "owner", ""), (3, "2026-12-23", 200.0, "owner (S1615)", "owner", "")], (o, rows))
ck("A3 two audit lines 'vfuel_added'", q(p, "SELECT COUNT(*) FROM rm_audit WHERE action='vfuel_added' AND who='owner (S1615)'")[0][0] == 2)
o = run(p)
ck("A4 again: nothing written ('already there')", "S1615 WRITTEN 0" in o and o.count("already there") == 2 and q(p, "SELECT COUNT(*) FROM rm_vfuel")[0][0] == 3, o)
ck("A5 the 18-Dec fill typed by Shivani untouched", q(p, "SELECT by_whom, voided_at FROM rm_vfuel WHERE day='2026-12-18'") == [("Shivani", "")])
o = run(p, "--undo")
ck("A6 --undo voids this kit's two rows only, kept, with an audit line each", "S1615 UNDONE 2" in o and q(p, "SELECT COUNT(*) FROM rm_vfuel WHERE by_whom='owner (S1615)' AND voided_at<>''")[0][0] == 2
   and q(p, "SELECT voided_at FROM rm_vfuel WHERE day='2026-12-18'") == [("",)] and q(p, "SELECT COUNT(*) FROM rm_audit WHERE action='vfuel_voided'")[0][0] == 2, o)
o = run(p)
ck("A7 after an undo a run writes them again (the voided rows do not count)", "S1615 WRITTEN 2" in o, o)
p2 = os.path.join(d, "b.db"); mk(p2, extra=False)
o = run(p2)
ck("A8 a database without rm_vfuel is refused, nothing written", "S1615 REFUSED" in o, o)
print("RESULT S1615 %d/%d" % (sum(R), len(R)))
