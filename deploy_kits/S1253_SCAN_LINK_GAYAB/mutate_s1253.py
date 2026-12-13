#!/usr/bin/env python3
# mutate_s1253.py <layout dir> <m1|m2|m3|m4> -- makes one broken copy for the control; each must turn the walk red.
import sys

LAY, M = sys.argv[1], sys.argv[2]
EDITS = {
    "m1": ("scan_gayab.py", "        if r and r[1] == \"removed\":\n", "        if False:\n"),
    "m2": ("scan_gayab.py", "            if _effective(con, bid):\n", "            if False:\n"),
    "m3": ("scan_ask.py", "    return (free + held)[:keep_n]\n", "    return out[:keep_n]\n"),
    "m4": ("purchase_app.py", "and _s1253_keep(con, r[0], r[1], who):", "and False:"),
}
f, a, b = EDITS[M]
p = "%s/%s" % (LAY, f)
t = open(p, encoding="utf-8").read()
if t.count(a) != 1:
    sys.exit("!! mutant %s: anchor found %d times" % (M, t.count(a)))
open(p, "w", encoding="utf-8").write(t.replace(a, b))
print("MUTANT", M, f)
