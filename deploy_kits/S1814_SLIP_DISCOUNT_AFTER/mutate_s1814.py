#!/usr/bin/env python3
"""mutate_s1814.py <finance dir> <m1..m8> -- one fault put into the new file; the walk must go red on each."""
import sys
F, m = sys.argv[1] + "/slip_discount.py", sys.argv[2]
M = {"m1": ("and amt <= lim\n", "\n"),
     "m2": ('    if role_of(con, who) != "owner":\n', '    if False:\n'),
     "m3": ('                    it["d"], hit = 0, True', '                    hit = True'),
     "m4": ('        if was and not _may_off(was, who, rl == "owner"):', '        if False:'),
     "m5": ("        if tied:", "        if False:"),
     "m6": ("        if _full_in_docterz(con, s, line, rate):", "        if False:"),
     "m7": ('            con.execute("UPDATE slip_item SET discount_p=0 WHERE id=?", (a["item_id"],))', "            pass"),
     "m8": ('    if r["state"] == "pending" or r["own"]:', '    if r["state"] == "pending":')}
a, b = M[m]
s = open(F, encoding="utf-8").read()
assert s.count(a) == 1, (m, s.count(a))
open(F, "w", encoding="utf-8").write(s.replace(a, b))
