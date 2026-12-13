#!/usr/bin/env python3
# mutate_s1257.py <layout dir> <m1..m4> -- one broken copy for the control; each must turn the walk red on a case of its own.
import sys

LAY, M = sys.argv[1], sys.argv[2]
EDITS = {
    "m1": ("        if con.execute(\"SELECT 1 FROM s1257_told WHERE scan=?\", (sid,)).fetchone():\n            continue\n", ""),
    "m5": ("        ps, pf = _s1257_push(con, x)\n", "        ps, pf = 0, 0\n"),
    "m2": ("        if since and (not made or made < since):\n            continue\n", ""),
    "m3": ("    if len(win) == 2 and not (win[0].strip() <= hm <= win[1].strip()):\n        return 0\n", ""),
    "m6": ("    if _s1257_off() or step == 2 or not n:\n        return h\n", "    return h\n"),
    "m4": ("    if vnorm == \"AMIRBILLS\" and int(ref) == 1 and _s1257_on(con):\n        return None\n", ""),
}
a, b = EDITS[M]
p = "%s/amir_visit.py" % LAY
if M == "m6":
    p = "%s/amir_day.py" % LAY
t = open(p, encoding="utf-8").read()
if t.count(a) != 1:
    sys.exit("!! mutant %s: anchor found %d times" % (M, t.count(a)))
open(p, "w", encoding="utf-8").write(t.replace(a, b))
print("MUTANT", M)
