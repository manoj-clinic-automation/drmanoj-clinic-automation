#!/usr/bin/env python3
"""mutate_s1807.py <root> <m1..m6> -- one fault put into the new files; the walk must go red on each."""
import sys
R, m = sys.argv[1] + "/staff_register/", sys.argv[2]
M = {"m1": ("no_punch.py", "if not days or sorted(days) != sorted(seen):", "if not days:"),
     "m2": ("no_punch.py", "return w if w and days and set(days) <= w[\"days\"] else None", "return w"),
     "m3": ("no_punch.py", "            if _approved(con, ym):\n", "            if False:\n"),
     "m4": ("no_punch.py", "            con.execute(\"INSERT INTO no_punch_confirm(", "            con.execute(\"INSERT OR REPLACE INTO daily_register(reg_date,staff_id,absence_type) VALUES('2026-12-16',?,'leave_sanctioned')\", (sid,))\n            con.execute(\"INSERT INTO no_punch_confirm("),
     "m5": ("no_punch.py", "        if confirmed(con, sid, d[:7], open_days(con, sid)[0]):", "        if False:"),
     "m6": ("salary_month.py", "    todo = [r for r in rows if r[\"left\"] and not r[\"at\"]]", "    todo = []")}
f, a, b = M[m]
s = open(R + f, encoding="utf-8").read()
assert s.count(a) == 1, (m, s.count(a))
open(R + f, "w", encoding="utf-8").write(s.replace(a, b))
