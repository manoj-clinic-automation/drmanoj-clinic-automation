"""step_s1462.py <finance dir> <finance.db> -- the install's one data step: the lab reports of the last 30 days that lie on another patient's ID are held, and
those whose ONE right patient is certain (the same name and a test waiting) are filed there. The rest wait for one tap on Report baaki. Prints counts only.
Each move is undone with 'Wapas' on the page for two days."""
import sqlite3
import sys

sys.path.insert(0, sys.argv[1])
import slip_log as SL                                       # noqa: E402

con = sqlite3.connect(sys.argv[2], timeout=30)
con.row_factory = sqlite3.Row
SL.ensure(con)
SL.pend_ensure(con)
left, filed = SL.s1462_settle_certain(con, "system S1462")
SL.noid_sweep(con)
n = con.execute("SELECT COUNT(*) FROM lab_hold").fetchone()[0]
con.close()
print("STEP S1462: %d report(s) were on another patient's ID; %d filed on the right patient, %d wait for one tap" % (n, filed, left))
