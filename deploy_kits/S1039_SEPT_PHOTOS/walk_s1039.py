#!/usr/bin/env python3
"""walk_s1039.py -- kit S1039_SEPT_PHOTOS. usage: walk_s1039.py <finance dir (records.py, check_screens.py ...)> <db copy> <s1039_sept.py> <scratch>
On a COPY of the database: the real check screens' parked list (check_screens._parked) before / after / undone. Counts only.
The control: --dry must find at least one open parked photo before the cut-off (the walk is meaningless otherwise)."""
import os
import sqlite3
import subprocess
import sys

FIN, DBC, STEP, SCR = sys.argv[1:5]
os.makedirs(SCR, exist_ok=True)
AUD = os.path.join(SCR, "audit.json")
if os.path.exists(AUD):
    os.remove(AUD)
sys.path.insert(0, FIN)
import records as R  # noqa: E402
import check_screens as CS  # noqa: E402
CS.R = R
res = []


def ok(n, c):
    res.append(bool(c))
    print(("PASS " if c else "FAIL ") + n)


def parked():
    con = sqlite3.connect(DBC)
    con.row_factory = sqlite3.Row
    try:
        return [r["day"] for r in CS._parked(con)]
    finally:
        con.close()


def run(a):
    env = dict(os.environ, FINANCE_DB=DBC, S1039_AUDIT=AUD)
    return subprocess.run([sys.executable, "-B", STEP, a], env=env, capture_output=True, text=True, timeout=120).stdout.strip()


p0 = parked()
old0, new0 = sum(1 for d in p0 if d < "2026-10-01"), sum(1 for d in p0 if d >= "2026-10-01")
d = run("--dry")
ok("X01 the control: open parked photos before 01-Oct exist and --dry counts the same (%d)" % old0, old0 > 0 and ("before 2026-10-01 %d " % old0) in d)
ok("X02 --dry writes nothing", parked() == p0 and not os.path.exists(AUD))
a = run("--apply")
p1 = parked()
ok("X03 --apply: none before 01-Oct left on the X-ray check screen; those from it untouched", "APPLIED: %d closed" % old0 in a
   and sum(1 for x in p1 if x < "2026-10-01") == 0 and sum(1 for x in p1 if x >= "2026-10-01") == new0)
con = sqlite3.connect(DBC)
rows = con.execute("SELECT answer, answered_by FROM record_check WHERE answered_by LIKE '%S1039%'").fetchall()
con.close()
ok("X04 each closed with the answer every list honours and S1039's own words", len(rows) == old0 and all(r[0] == "not_xray" for r in rows))
ok("X05 --apply again: nothing more to close", "nothing open before" in run("--apply"))
u = run("--undo")
ok("X06 --undo: every one back on the screen", ("UNDONE: %d put back" % old0) in u and parked() == p0)
run("--apply")
con = sqlite3.connect(DBC)
k = con.execute("SELECT key FROM record_check WHERE answered_by LIKE '%S1039%' LIMIT 1").fetchone()[0]
con.execute("UPDATE record_check SET answered_by='shavez' WHERE key=?", (k,))
con.commit()
con.close()
u = run("--undo")
ok("X07 --undo keeps an answer someone gave since", ("UNDONE: %d put back . 1 kept" % (old0 - 1)) in u)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if all(res) else "RED"))
