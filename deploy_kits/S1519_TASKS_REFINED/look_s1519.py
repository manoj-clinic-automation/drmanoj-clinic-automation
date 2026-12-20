#!/usr/bin/env python3
"""look_s1519.py <new files> <finance dir> <finance.db> -- the new page's reading of the live jobs, on a private copy. Counts only: no job's words, nothing live written."""
import os
import sqlite3
import sys

new, fin, db = [os.path.abspath(a) for a in sys.argv[1:4]]
copy = os.path.join(os.getcwd(), "look.db")
src = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30)
dst = sqlite3.connect(copy)
src.backup(dst)
src.close()
dst.close()
os.environ["FINANCE_DB"] = copy
sys.path[:0] = [new, fin]
import aaj_kaam as K                                                      # noqa: E402
import task_desk as TD                                                    # noqa: E402
import escalate as E                                                      # noqa: E402

for m, n in ((K, "aaj_kaam"), (TD, "task_desk"), (E, "escalate")):
    if os.path.dirname(os.path.abspath(m.__file__)) != new:
        raise SystemExit("LOOK RED: %s was read from %s" % (n, m.__file__))
con = sqlite3.connect(copy, timeout=30)
try:
    was = con.execute("SELECT COUNT(*) FROM aaj_task WHERE state='open'").fetchone()[0]
    ans = con.execute("SELECT COUNT(*) FROM aaj_task WHERE state IN ('done','cant')").fetchone()[0]
except sqlite3.Error:
    was = ans = 0
TD.ensure(con)
s = TD.state(con, "manoj")
c = s["counts"]
print("   jobs: %d open and %d answered in the table; the page: %d to see, %d late, %d open; finished in 30 days %d" % (was, ans, c["see"], c["late"], c["open"], len(s["closed"])))
print("   who can be given a job: %s" % ", ".join(p["name"] for p in s["people"]))
print("   phone alerts switched on: %s" % (", ".join(p["name"] for p in s["people"] if p["phone"]) or "nobody"))
shown = sum(len(TD.staff_data(con, p["key"])["jobs"]) for p in s["people"] if p["key"] not in ("shivani", "alisha"))
print("   on the staff's own lists: %d" % shown)
E._s1519()
rd = K.Reader(copy)
old = sum(1 for k in rd.people for t in K.tasks_of_person(rd, k) if t["state"] == "open")
rd.close()
ok = c["see"] + c["late"] + c["open"] == len(s["jobs"]) and (len(s["jobs"]) == was + ans) and old == was and s["people"]
print("LOOK OK" if ok else "LOOK RED: %d on the page, %d + %d in the table, %d on the old lists" % (len(s["jobs"]), was, ans, old))
